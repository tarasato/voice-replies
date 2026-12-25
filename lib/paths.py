import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.environ.get("LOCAL_VOICE_HOME") or os.path.expanduser("~/.local/share/local-voice")  # venv + model
CONF = os.path.expanduser("~/.config/local-voice")  # mute, voice
RUN = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or os.path.expanduser("~/.cache"), "local-voice")
PYTHON, MODEL = HOME + "/venv/bin/python", HOME + "/VoxCPM2"
MUTE, SOCK, LOG = CONF + "/mute", RUN + "/sock", RUN + "/log"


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
