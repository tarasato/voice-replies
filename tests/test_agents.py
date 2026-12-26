"""What reaches the speaker from each agent, and the command /cvoice in Hermes. The speaker is a stand-in: no model, no sound."""
import importlib.util, json, os, re, socket, subprocess, sys, tempfile, types, unittest

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load():
    """The plugin as Hermes loads it: a package whose name is not its folder's."""
    spec = importlib.util.spec_from_file_location("plugin_under_test", ROOT + "/__init__.py", submodule_search_locations=[ROOT])
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="vr ")
        self.addCleanup(tmp.cleanup)
        self.home = tmp.name
        os.makedirs(self.home + "/data/venv/bin")
        open(self.home + "/data/venv/bin/python", "w").close()  # "set up"
        os.mkdir(self.home + "/run")
        kept = dict(os.environ)
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(kept)))
        os.environ.pop("CLAUDE_PROJECT_DIR", None)
        os.environ.update(HOME=self.home, VOICE_REPLIES_HOME=self.home + "/data", VOICE_REPLIES_RUN=self.home + "/run")
        self.speaker = socket.socket(socket.AF_UNIX)
        self.addCleanup(self.speaker.close)
        self.speaker.bind(self.home + "/run/sock")
        self.speaker.listen(8)

    def heard(self, wait=5.0):
        """The next message for the speaker, or None."""
        self.speaker.settimeout(wait)
        try:
            c, _ = self.speaker.accept()
        except TimeoutError:
            return None
        with c, c.makefile("r", encoding="utf-8") as f:
            return json.load(f)


def declared(agent, event):
    """The command that the manifest gives to an agent for an event."""
    said = json.loads(read("hooks/hooks.json")) if agent == "claude" else json.loads(read("plugin.json"))["extensions"]["com.openai"]["hooks"]
    (group,) = said["hooks"][event]
    (hook,) = group["hooks"]
    return hook["command"]


class Hook(Case):
    def hook(self, agent="claude", **said):
        subprocess.run(declared(agent, said["hook_event_name"]), shell=True, input=json.dumps(said).encode(), check=True,
                       env={**os.environ, "CLAUDE_PLUGIN_ROOT" if agent == "claude" else "PLUGIN_ROOT": ROOT})
        return self.heard(0.3)

    def test_the_end_of_a_turn_in_codex(self):
        said = {"session_id": "0199-a", "transcript_path": self.home + "/rollout.jsonl", "cwd": "/src/my-shop", "hook_event_name": "Stop", "model": "m",
                "turn_id": "1", "permission_mode": "default", "stop_hook_active": False, "last_assistant_message": "Done."}
        with open(said["transcript_path"], "w") as f:
            f.write(json.dumps({"type": "response_item", "payload": {"type": "message", "role": "user", "content": [{"type": "input_text", "text": "go"}]}}) + "\n")
        self.assertEqual(self.hook("codex", **said), {"text": "Done.", "session": "0199-a", "name": "my shop"})

    def test_telegram_is_not_read_twice_in_claude(self):
        turn = {"session_id": "s1", "cwd": "/src/shop-workspace"}
        self.assertEqual(self.hook(**turn, hook_event_name="PostToolUse", tool_input={"text": "Hi"}), {"text": "Hi", "session": "s1", "name": "shop"})
        self.assertIsNone(self.hook(**turn, hook_event_name="Stop", last_assistant_message="Sent."))
        self.assertEqual(self.hook(**turn, hook_event_name="Stop", last_assistant_message="Next.")["text"], "Next.")

    def test_silent_when_muted_and_for_sub_agents(self):
        self.assertIsNone(self.hook(session_id="s", agent_id="a", hook_event_name="Stop", last_assistant_message="x"))
        os.makedirs(self.home + "/.config/voice-replies")
        open(self.home + "/.config/voice-replies/mute", "w").close()
        self.assertIsNone(self.hook(session_id="s", hook_event_name="Stop", last_assistant_message="x"))

    def test_one_speaker_without_a_desktop_session(self):
        out = [subprocess.run([sys.executable, "-c", "import paths; print(paths.RUN)"], cwd=ROOT + "/lib", capture_output=True, text=True, check=True, env=env).stdout
               for env in ({"HOME": self.home}, {"HOME": self.home, "XDG_RUNTIME_DIR": f"/run/user/{os.getuid()}"})]
        if os.path.isdir(f"/run/user/{os.getuid()}"):
            self.assertEqual(*out)


class Context:
    """What of Hermes the plugin uses."""

    def __init__(self, surface="", folder=""):
        self.surface, self.folder, self.hooks, self.commands, self.skills = surface, folder, {}, {}, {}

    def session_surface(self):
        return self.surface

    def session_cwd(self):
        return self.folder

    def register_hook(self, name, call):
        self.hooks[name] = call

    def register_command(self, name, handler, description="", args_hint=""):
        self.commands[name] = handler

    def register_skill(self, name, path, description=""):
        self.skills[name] = (path, description)


class Hermes(Case):
    def setUp(self):
        super().setUp()
        self.session = {"HERMES_SESSION_CHAT_TYPE": "dm"}
        package = types.ModuleType("gateway")
        package.session_context = types.ModuleType("gateway.session_context")
        package.session_context.get_session_env = lambda name, default="": self.session.get(name, default)
        sys.modules.update({"gateway": package, "gateway.session_context": package.session_context})
        self.addCleanup(lambda: [sys.modules.pop(name) for name in ("gateway", "gateway.session_context")])
        self.plugin = load()

    def answer(self, platform, surface=None, wait=5.0, **more):
        ctx = Context(platform if surface is None else surface, "/src/my-shop")
        self.plugin.register(ctx)
        turn = {"session_id": "h1", "task_id": "t", "turn_id": "u", "user_message": "go", "assistant_response": "Done.", "conversation_history": [], "model": "m", **more}
        ctx.hooks["post_llm_call"](platform=platform, **turn)
        return self.heard(wait)

    def assertSilent(self, *args, **more):
        self.assertIsNone(self.answer(*args, wait=0.4, **more), (args, more))

    def test_answers_at_the_computer_and_in_a_chat_of_one_person(self):
        for platform in ("cli", "tui", "desktop"):
            self.assertEqual(self.answer(platform), {"text": "Done.", "session": "h1", "name": "my shop"})
        self.assertEqual(self.answer("telegram"), {"text": "Done.", "session": "h1", "name": "Hermes"})

    def test_what_is_not_read(self):
        for platform in ("subagent", "cron", "curator", "api_server"):
            self.assertSilent(platform, "telegram")
        for begin in ("[IMPORTANT: Background process p1 completed normally (exit code 0).", "[IMPORTANT: 2 background processes completed.", "[ASYNC DELEGATION COMPLETE — d1]"):
            self.assertSilent("cli", user_message=begin)
        self.assertSilent("cli", assistant_response="")
        self.session = {"HERMES_SESSION_CHAT_TYPE": "group"}
        self.assertSilent("telegram")

    def test_the_keys_of_hermes_go_nowhere(self):
        os.environ.update(OPENROUTER_API_KEY="x", TELEGRAM_BOT_TOKEN="x", PYTHONPATH="x", HSA_OVERRIDE_GFX_VERSION="11.0.0")
        left = self.plugin.environment()
        self.assertFalse({"OPENROUTER_API_KEY", "TELEGRAM_BOT_TOKEN", "PYTHONPATH"} & set(left))
        self.assertTrue({"HSA_OVERRIDE_GFX_VERSION", "HOME", "PATH"} <= set(left))

    def test_the_command(self):
        do = self.plugin.cvoice
        self.assertEqual(do("off", session_id="s", platform="cli"), "voice off")
        self.assertEqual(self.heard()["text"], "")  # what is being said stops
        self.assertTrue(os.path.exists(self.home + "/.config/voice-replies/mute"))
        self.assertEqual(do(" on "), "voice on")
        self.assertEqual(do("volume 35"), "volume: 35")
        self.assertIn("0 to 100", do("volume 350"))
        self.assertIn("voice: deep", do("voice deep"))
        self.assertIn("no voice called LICENSE", do("voice LICENSE"))
        self.assertIn("not set up yet: run bash ", do(""))  # the stand-in has no model
        for typed in ("say hello", "setup", "voice /etc/passwd", "voice ../x", "volume 10; ls", "off --x", "help"):
            self.assertEqual(do(typed), self.plugin.HELP, typed)

    def test_the_skill_and_the_command_exist(self):
        ctx = Context()
        self.plugin.register(ctx)
        self.assertEqual((list(ctx.commands), list(ctx.skills)), (["cvoice"], ["voice"]))
        path, description = ctx.skills["voice"]
        self.assertTrue(os.path.isfile(path))
        self.assertLessEqual(len(description), 60, "Hermes cuts it there")


class Manifests(unittest.TestCase):
    def test_all_say_the_same(self):
        claude, portable = json.loads(read(".claude-plugin/plugin.json")), json.loads(read("plugin.json"))
        hermes = dict(re.findall(r"(?m)^(\w+): *(.+)$", read("plugin.yaml")))
        for key in ("name", "version", "description"):
            self.assertEqual({claude[key], portable[key], hermes[key].strip('"')}, {claude[key]}, key)
        for path in (".claude-plugin/marketplace.json", ".agents/plugins/marketplace.json"):
            self.assertEqual([p["name"] for p in json.loads(read(path))["plugins"]], ["voice-replies"])


if __name__ == "__main__":
    unittest.main()
