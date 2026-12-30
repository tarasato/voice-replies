"""Is there a newer version of this plugin? The same file lies in voice-replies, quota-statusline and project-wiki.

  updates.py hook     when a session of Claude Code starts: says it once a day, and never waits for the network
  updates.py check    asks now
  updates.py update   brings the plugin to the newest version, with the program that installed it

It reads one public file, .claude-plugin/plugin.json of the repository on GitHub, at most once a day, and sends nothing about you or your
projects. NO_PLUGIN_UPDATE_CHECK=1 turns the daily look off, and so do the switches of Claude Code for its own updates.
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.realpath(__file__))
while not os.path.isfile(os.path.join(ROOT, ".claude-plugin", "plugin.json")) and os.path.dirname(ROOT) != ROOT:
    ROOT = os.path.dirname(ROOT)
DAY = 24 * 3600
SWITCHES = ("NO_PLUGIN_UPDATE_CHECK", "DISABLE_UPDATES", "DISABLE_AUTOUPDATER", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC")


def manifest():
    with open(os.path.join(ROOT, ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
        said = json.load(f)
    return said["name"], said["version"]


def newer(a, b):
    """Is version a newer than b? What is no version is not."""
    if not all(isinstance(v, str) and re.fullmatch(r"\d{1,6}(\.\d{1,6}){0,3}", v, re.ASCII) for v in (a, b)):
        return False
    a, b = ([int(n) for n in v.split(".")] + [0] * (3 - v.count(".")) for v in (a, b))
    return a > b


def memory(name):
    return os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache"), name, "updates.json")


def recall(name):
    try:
        with open(memory(name), encoding="utf-8") as f:
            said = json.load(f)
        return said if isinstance(said, dict) else {}
    except (OSError, ValueError):
        return {}


def remember(name, **more):
    path = memory(name)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        part = "%s.%d" % (path, os.getpid())
        with open(part, "w", encoding="utf-8") as f:
            json.dump({**recall(name), **more}, f)
        os.replace(part, path)
        return True
    except OSError:
        return False


def ask(name, patience=10):
    """The newest version on GitHub."""
    url = "https://raw.githubusercontent.com/tarasato/%s/main/.claude-plugin/plugin.json" % name
    with urllib.request.urlopen(url, timeout=patience) as answer:
        latest = json.loads(answer.read(100000))["version"]
    remember(name, latest=latest)
    return latest


def installer():
    """Who installed this copy, by the folder that it lies in, and the commands that bring it up to date."""
    name, parts = manifest()[0], ROOT.replace("\\", "/")
    if "/plugins/cache/" in parts:
        base = parts.split("/plugins/cache/")[0]
        if os.path.basename(base) == ".codex" or base == os.environ.get("CODEX_HOME", "").replace("\\", "/"):
            return "codex", [["codex", "plugin", "marketplace", "upgrade", name]], {}
        # The profile that has this copy, which need not be the one of this shell.
        own = {} if base == os.path.join(os.path.expanduser("~"), ".claude").replace("\\", "/") else {"CLAUDE_CONFIG_DIR": base}
        # `plugin update` alone only looks at the copy of the marketplace on this computer.
        return "claude", [["claude", "plugin", "marketplace", "update", name], ["claude", "plugin", "update", "%s@%s" % (name, name)]], own
    if "/.hermes/" in parts:
        return "hermes", [["hermes", "plugins", "update", name]], {}
    return "git", [["git", "-C", ROOT, "pull", "--ff-only"]], {}


AFTER = {"claude": "Type /reload-plugins in the sessions that are open.", "codex": "Start Codex again.", "hermes": "Start Hermes again.", "git": ""}


def hook():
    name, version = manifest()
    if any(os.environ.get(s, "").lower() not in ("", "0", "false") for s in SWITCHES):
        return
    known, now = recall(name), time.time()

    def is_due(key):
        at = known.get(key)
        return not isinstance(at, (int, float)) or not 0 <= now - at < DAY
    # Noted before it asks, so that ten sessions at once ask once, and a computer without a network not at every start.
    if is_due("asked") and remember(name, asked=now):
        apart = {"creationflags": 0x08000200} if os.name == "nt" else {"start_new_session": True}   # no window, a group of its own
        subprocess.Popen([sys.executable, os.path.realpath(__file__), "ask"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **apart)
    if newer(known.get("latest"), version) and is_due("told") and remember(name, told=now):
        line = " && ".join(" ".join(c) for c in installer()[1])
        print(json.dumps({"systemMessage": "%s %s is out (you have %s). In a shell: %s" % (name, known["latest"], version, line)}))


def check():
    name, version = manifest()
    latest = ask(name)
    return "%s %s is out, you have %s." % (name, latest, version) if newer(latest, version) else "%s %s is the newest version." % (name, version)


def update():
    name, version = manifest()
    try:
        latest = ask(name)
        if not newer(latest, version):
            return "%s %s is the newest version." % (name, version)
    except (OSError, ValueError, KeyError):
        latest = None   # the program that installs says what is wrong
    who, commands, more = installer()
    for command in commands:
        try:
            done = subprocess.run(command, stdin=subprocess.DEVNULL, env={**os.environ, **more}, shell=os.name == "nt")
        except OSError:
            sys.exit("%s is not here. Nothing changed." % command[0])
        if done.returncode:
            sys.exit("This did not work: %s" % " ".join(command))
    return " ".join(filter(None, ["%s: %s -> %s." % (name, version, latest) if latest else "Done.", AFTER[who]]))


def main(word):
    if word in ("hook", "ask"):
        try:
            hook() if word == "hook" else ask(manifest()[0])
        except Exception:   # a session never fails because of this
            pass
    elif word in ("check", "update"):
        try:
            print({"check": check, "update": update}[word]())
        except (OSError, ValueError, KeyError) as e:
            sys.exit("GitHub could not be asked: %s" % e)
    else:
        sys.exit("usage: updates.py check | update")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
