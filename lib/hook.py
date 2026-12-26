"""The hook of Claude Code (PostToolUse of the Telegram reply tool, and Stop) and of Codex (Stop); the plugin
for Hermes starts it too. Hands the text to speakd.py and returns at once. A turn that already spoke through
Telegram is not read again from the terminal, and turns started by background notifications (not by the
owner) are not read either."""
import json, os, re, shutil, socket, subprocess, sys, time

from paths import *


def send(text, session="", name=""):
    if text and (os.path.exists(MUTE) or not os.path.exists(PYTHON)):  # muted, or not set up yet
        return
    os.makedirs(RUN, mode=0o700, exist_ok=True)
    started = False
    for _ in range(60):
        try:
            with socket.socket(socket.AF_UNIX) as s:
                s.settimeout(2)
                s.connect(SOCK)
                s.sendall(json.dumps({"text": text, "session": session, "name": name}).encode())
            return
        except OSError:
            if not text:
                return
        if not started:
            started = True
            log = open(LOG, "w")
            cmd = [PYTHON, "-W", "ignore", ROOT + "/lib/speakd.py"]
            if shutil.which("systemd-run"):  # its own scope: survives the hook, and keeps speaking on a busy CPU
                cmd = ["systemd-run", "--user", "--scope", "-q", "-p", "CPUWeight=10000"] + cmd
            subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)
        time.sleep(0.25)


def by_owner(transcript):
    """False when the newest prompt in the transcript is a background notification."""
    try:
        with open(transcript, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 3_000_000))
            rows = f.read().decode("utf-8", "ignore").splitlines()
    except OSError:
        return True
    for row in reversed(rows):
        if '"type":"user"' not in row or '"tool_result"' in row:
            continue
        try:
            r = json.loads(row)
        except ValueError:
            continue
        if r.get("type") == "user" and not r.get("isMeta") and not r.get("isSidechain"):
            return "<task-notification>" not in json.dumps(r.get("message", {}).get("content", ""))
    return True


def main():
    d = json.load(sys.stdin)
    if d.get("agent_id"):
        return  # a sub-agent
    folder = os.path.basename(os.environ.get("CLAUDE_PROJECT_DIR") or d.get("cwd") or "")
    who = str(d.get("session_id", "")), re.sub(r"[-_ ]+", " ", re.sub(r"[-_ ]workspace$", "", folder))
    mark = os.path.join(RUN, "told-" + "".join(c for c in str(d.get("session_id", "")) if c.isalnum() or c == "-"))
    if d.get("hook_event_name") == "PostToolUse":
        text = (d.get("tool_input") or {}).get("text", "")
        os.makedirs(RUN, mode=0o700, exist_ok=True)
        open(mark, "w").close()
        send(text, *who)
    elif d.get("hook_event_name") == "Stop":
        if os.path.exists(mark):
            os.unlink(mark)
        elif by_owner(d.get("transcript_path", "")):
            send(d.get("last_assistant_message") or "", *who)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass  # never get in the agent's way
