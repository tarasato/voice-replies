import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if not os.environ.get("XDG_RUNTIME_DIR") and hasattr(os, "getuid") and os.path.isdir(f"/run/user/{os.getuid()}"):
    os.environ["XDG_RUNTIME_DIR"] = f"/run/user/{os.getuid()}"  # started outside the desktop session: still the same speaker, and the player needs it
HOME = os.environ.get("VOICE_REPLIES_HOME") or os.path.expanduser("~/.local/share/voice-replies")  # venv + model
CONF = os.path.expanduser("~/.config/voice-replies")  # mute, voice, volume
RUN = os.environ.get("VOICE_REPLIES_RUN") or os.path.join(os.environ.get("XDG_RUNTIME_DIR") or os.path.expanduser("~/.cache"), "voice-replies")
PYTHON, MODEL = HOME + "/venv/bin/python", HOME + "/VoxCPM2"
MUTE, SOCK, LOG = CONF + "/mute", RUN + "/sock", RUN + "/log"


def volume():
    """0-1. The user sets 0-100."""
    try:
        return min(max(int(open(CONF + "/volume").read()), 0), 100) / 100
    except (OSError, ValueError):
        return 0.8


def voice_file():
    """The chosen voice: a name in voices/, or the path of any clip."""
    try:
        name = open(CONF + "/voice").read().strip()
    except OSError:
        name = ""
    for p in (name, f"{ROOT}/voices/{name}.wav"):
        if name and os.path.isfile(p):
            return p
    return ROOT + "/voices/baritone.wav"
