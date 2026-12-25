"""Speaks Claude's messages on this computer's speaker with VoxCPM2 (local, nothing leaves the machine).
Started by hook.py when there is something to say; ends after IDLE seconds and frees the GPU memory."""
import fcntl, json, os, queue, shutil, socket, subprocess, sys, threading, time

from paths import *
from say_text import kind, spoken

os.environ["HF_HUB_OFFLINE"] = "1"
IDLE, STEPS = 10 * 60, 6  # seconds, quality steps
os.makedirs(RUN, mode=0o700, exist_ok=True)
lock = open(RUN + "/lock", "w")
try:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
except OSError:
    sys.exit(0)  # one is running

last, player, playing, heard = time.time(), None, "", ("", 0.0)
until = 0.0  # when the sound already handed to the player ends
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
    global until
    for k in [who] if who else list(turns):
        turns[k] = turns.get(k, 0) + 1
    p = player
    if p and p.poll() is None and who in ("", playing):
        p.terminate()
        until = 0.0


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
            lines = introduce(m.get("name") or "", spoken(m["text"]))
            for i, line in enumerate(lines):
                todo.put((who, turns.setdefault(who, 0), i, len(lines), line))


def play():
    global player, playing, last
    ended = 0.0
    while True:
        who, t, i, path = wavs.get()
        if t == turns[who]:
            playing = who
            if i and ended:
                print("gap %.1f s" % (time.time() - ended), flush=True)
            player = subprocess.Popen(play_command(path))
            if t != turns[who]:
                player.terminate()
            player.wait()
            last = ended = time.time()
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
    """How fully voiced the loud part is, 0-1. A whispered line, or a whispered word inside it, scores low."""
    y = librosa.resample(w.astype(np.float32), orig_sr=rate, target_sr=16000)
    _, has, _ = librosa.pyin(y, fmin=50, fmax=350, sr=16000)
    r = librosa.feature.rms(y=y, hop_length=512)[0]
    k = min(len(r), len(has))
    loud = r[:k] > r.max() * 0.1
    longest = run = 0
    for whisper in loud & ~has[:k]:
        run = run + 1 if whisper else 0
        longest = max(longest, run)
    seconds = longest * 512 / 16000
    return max(float((has[:k] & loud).sum() / max(loud.sum(), 1)) - max(seconds - 0.3, 0), 0.0)


def tidy(w):
    """Cut the silence the model puts around a line (up to a second) and shorten long pauses inside it."""
    parts = librosa.effects.split(w, top_db=35, frame_length=2048, hop_length=512)
    edge, pause = int(rate * 0.04), int(rate * 0.28)
    out = []
    for n, (a, b) in enumerate(parts):
        if n:
            out.append(w[parts[n - 1][1]:a][:pause])
        out.append(w[a:b])
    return np.concatenate([w[max(parts[0][0] - edge, 0):parts[0][0]], *out, w[parts[-1][1]:][:edge]]) if len(parts) else w


def make(line):
    clip = voice_file()
    english = os.path.splitext(clip)[0] + ".en.wav"  # the same voice speaking English
    if kind(line) == "en" and os.path.exists(english):
        clip = english
    k = {"reference_wav_path": clip}
    said = os.path.splitext(clip)[0] + ".txt"  # what the clip says, if known: keeps the voice steadier
    if os.path.exists(said):
        k.update(prompt_wav_path=clip, prompt_text=open(said, encoding="utf-8").read().strip())
    return np.asarray(model.generate(text=line, cfg_value=2.0, inference_timesteps=STEPS, **k)).squeeze()


print("ready", flush=True)
n, held = 0, []
while True:
    try:
        who, t, i, count, line = todo.get(timeout=30)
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
        v, spent = voiced(w), time.time() - s
        # Some lines come out whispered: try once more and keep the fuller one, if that leaves no hole in the speech.
        if v < 0.65 and t == turns[who] and (i <= 1 or until - time.time() > spent * 1.5)  # nothing plays before the second line is ready:
            w2 = make(line)
            v2 = voiced(w2)
            if v2 > v:
                w, v = w2, v2
    except Exception as e:
        print("failed", type(e).__name__, e, flush=True)
        continue
    w = tidy(w)
    w = w * min(0.1 / max(float(np.sqrt(np.mean(w**2))), 1e-4), 0.95 / max(float(np.abs(w).max()), 1e-4))  # even loudness
    n += 1
    path = f"{RUN}/{n}.wav"
    sf.write(path, np.concatenate([w, np.zeros(int(rate * 0.08), dtype=w.dtype)]), rate)
    print("line %d chars, %.1f s of sound in %.1f s, voiced %.0f%%" % (len(line), len(w) / rate, time.time() - s, v * 100), flush=True)
    if torch.cuda.is_available():
        torch.cuda.empty_cache()  # give spare GPU memory back to the desktop
    if i == 0:
        held = []
    held.append((len(w) / rate + 0.08, (who, t, i, path)))
    if i or count == 1:  # the first line waits for the second, so the speech does not stop between them
        for seconds, item in held:
            until = max(until, time.time()) + seconds
            wavs.put(item)
        held = []
