"""Speaks Claude's messages on this computer's speaker with VoxCPM2 (local, nothing leaves the machine).
Started by hook.py when there is something to say; ends after IDLE seconds and frees the GPU memory."""
import fcntl, json, os, queue, shutil, socket, subprocess, sys, threading, time

from paths import *
from say_text import spoken

os.environ["HF_HUB_OFFLINE"] = "1"
IDLE, STEPS = 10 * 60, 6  # seconds, quality steps
os.makedirs(RUN, mode=0o700, exist_ok=True)
lock = open(RUN + "/lock", "w")
try:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
except OSError:
    sys.exit(0)  # one is running

last, player, playing, heard = time.time(), None, "", ("", 0.0)
turns = {}  # session: number of its newest message. A new message replaces that session's old one; other sessions wait
todo, wavs = queue.Queue(), queue.Queue(maxsize=4)


def play_command(path):
    v = volume()
    for cmd in (["pw-play", "--volume", str(v)], ["paplay", "--volume", str(int(65536 * v))], ["afplay", "-v", str(v)], ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", "-volume", str(int(100 * v))]):
        if shutil.which(cmd[0]):
            return cmd + [path]
    sys.exit("no audio player found (pw-play, paplay, afplay or ffplay)")


def stop(who):
    """Drop what this session was saying; an empty name means every session."""
    for k in [who] if who else list(turns):
        turns[k] = turns.get(k, 0) + 1
    p = player
    if p and p.poll() is None and who in ("", playing):
        p.terminate()


def introduce(name, lines):
    """Say the project's name first when it is not the one that spoke last."""
    try:
        before = open(RUN + "/speaker").read()
    except OSError:
        before = name
    if name and lines:
        with open(RUN + "/speaker", "w") as f:
            f.write(name)
        if name != before:
            lines[0] = name + ", " + lines[0]
    return lines


def listen(srv):
    global last, heard
    while True:
        c, _ = srv.accept()
        with c:
            try:
                c.settimeout(2)
                m = json.loads(c.makefile("r", encoding="utf-8").read())
            except (OSError, ValueError):
                continue
        last = time.time()
        if m.get("text") and m["text"] == heard[0] and last - heard[1] < 15:
            continue  # the same message through two hooks
        heard = (m.get("text"), last)
        who = m.get("session") or ""
        stop(who)
        if m.get("text") and not os.path.exists(MUTE):
            for line in introduce(m.get("name") or "", spoken(m["text"])):
                todo.put((who, turns.setdefault(who, 0), line))


def play():
    global player, playing, last
    while True:
        who, t, path = wavs.get()
        if t == turns[who]:
            playing = who
            player = subprocess.Popen(play_command(path))
            if t != turns[who]:
                player.terminate()
            player.wait()
            last = time.time()
        os.unlink(path)


play_command("")  # stop here when nothing can play sound
if os.path.exists(SOCK):
    os.unlink(SOCK)
srv = socket.socket(socket.AF_UNIX)
srv.bind(SOCK)
srv.listen(8)
threading.Thread(target=listen, args=(srv,), daemon=True).start()
threading.Thread(target=play, daemon=True).start()

import librosa, numpy as np, soundfile as sf, torch

if torch.version.hip:  # AMD
    torch.backends.cudnn.enabled = False  # MIOpen compiles again for every new length: up to 8x slower
from voxcpm import VoxCPM

model = VoxCPM.from_pretrained(MODEL, load_denoiser=False, optimize=False)
rate = model.tts_model.sample_rate


def voiced(w):
    """Share of the loud part that has a pitch, 0-1. A whispered or breathy line scores low."""
    y = librosa.resample(w.astype(np.float32), orig_sr=rate, target_sr=16000)
    _, has, _ = librosa.pyin(y, fmin=50, fmax=350, sr=16000)
    r = librosa.feature.rms(y=y, hop_length=512)[0]
    k = min(len(r), len(has))
    loud = r[:k] > r.max() * 0.1
    return float((has[:k] & loud).sum() / max(loud.sum(), 1))


def make(line):
    clip = voice_file()
    k = {"reference_wav_path": clip}
    said = os.path.splitext(clip)[0] + ".txt"  # what the clip says, if known: keeps the voice steadier
    if os.path.exists(said):
        k.update(prompt_wav_path=clip, prompt_text=open(said, encoding="utf-8").read().strip())
    return np.asarray(model.generate(text=line, cfg_value=2.0, inference_timesteps=STEPS, **k)).squeeze()


print("ready", flush=True)
n = 0
while True:
    try:
        who, t, line = todo.get(timeout=30)
    except queue.Empty:
        if time.time() - last > IDLE:
            os.unlink(SOCK)
            os._exit(0)
        continue
    if t != turns[who]:
        continue
    s = time.time()
    try:
        w = make(line)
        v = voiced(w)
        if v < 0.65 and t == turns[who]:  # some lines come out whispered: try once more, keep the fuller one
            w2 = make(line)
            v2 = voiced(w2)
            if v2 > v:
                w, v = w2, v2
    except Exception as e:
        print("failed", type(e).__name__, e, flush=True)
        continue
    w = w * min(0.1 / max(float(np.sqrt(np.mean(w**2))), 1e-4), 0.95 / max(float(np.abs(w).max()), 1e-4))  # even loudness
    n += 1
    path = f"{RUN}/{n}.wav"
    sf.write(path, np.concatenate([w, np.zeros(int(rate * 0.25), dtype=w.dtype)]), rate)
    print("line %d chars, %.1f s of sound in %.1f s, voiced %.0f%%" % (len(line), len(w) / rate, time.time() - s, v * 100), flush=True)
    if torch.cuda.is_available():
        torch.cuda.empty_cache()  # give spare GPU memory back to the desktop
    wavs.put((who, t, path))
