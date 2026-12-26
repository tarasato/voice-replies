"""voice-replies in Hermes Agent: its answers are read aloud, and the command /cvoice. No other agent reads this file."""
import json, os, re, subprocess, sys, threading

HERE = os.path.dirname(os.path.abspath(__file__))
CVOICE = os.path.join(HERE, "bin", "cvoice")
AT_THE_COMPUTER = ("cli", "tui", "desktop", "acp")
# How a turn begins that Hermes started itself, when something in the background ended.
NOT_A_PERSON = re.compile(r"\s*\[(?:IMPORTANT: (?:\d+ background|Background process)|Background process|ASYNC DELEGATION)")
# What /cvoice takes. It can come from a chat, so no file of the computer can be named and nothing be said through it.
WORDS = re.compile(r"on|off|stop|status|volume(?: \d+)?|voice(?: [\w-]+)?")
HELP = """/cvoice off, /cvoice on: mute, unmute
/cvoice stop: stop the current speech
/cvoice volume 60: how loud, 0 to 100
/cvoice voice deep: another voice; without a name, which there are
/cvoice status: muted or not, loaded or not
The first setup and a clip of your own need a terminal on the computer:
bash {0} setup
bash {0} voice CLIP.wav""".format(CVOICE.replace(os.path.expanduser("~"), "~", 1))


def environment():
    """Without what belongs to Hermes: its keys, and settings for its own Python."""
    return {k: v for k, v in os.environ.items() if not re.search("^PYTHON|KEY|TOKEN|SECRET|PASSWORD", k)}


def read_aloud(text, session, folder):
    """The hook of the other agents, in a process of its own: Hermes never waits for the speaker."""
    said = {"hook_event_name": "Stop", "session_id": session, "cwd": folder, "last_assistant_message": text}
    p = subprocess.Popen([sys.executable, os.path.join(HERE, "lib", "hook.py")], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, env=environment(), start_new_session=True)
    p.stdin.write(json.dumps(said).encode())
    p.stdin.close()
    threading.Thread(target=p.wait, daemon=True).start()


def cvoice(typed="", **_):
    words = typed.split() or ["status"]
    if not WORDS.fullmatch(" ".join(words)):
        return HELP
    r = subprocess.run(["bash", CVOICE, *words], cwd=os.path.join(HERE, "voices"), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, timeout=20, env=environment())
    return r.stdout.strip()


def register(ctx):
    def answered(assistant_response="", user_message="", session_id="", platform="", **_):
        if not assistant_response or NOT_A_PERSON.match(str(user_message)):
            return
        if platform in AT_THE_COMPUTER:
            read_aloud(assistant_response, session_id, ctx.session_cwd())
        elif platform == ctx.session_surface():  # a chat, and not a sub-agent or a timer that works for one
            from gateway.session_context import get_session_env
            if get_session_env("HERMES_SESSION_CHAT_TYPE", "") == "dm":  # nobody asked to hear a whole group
                read_aloud(assistant_response, session_id, "Hermes")

    ctx.register_hook("post_llm_call", answered)
    ctx.register_command("cvoice", cvoice, description="Your agent's voice: mute it, stop it, change it", args_hint="on | off | stop | status | volume 60 | voice NAME")
    ctx.register_skill("voice", os.path.join(HERE, "skills", "voice", "SKILL.md"), "Mute, stop or change the voice that reads the answers.")
