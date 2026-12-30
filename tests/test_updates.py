"""updates.py, without a network: python3 tests/test_updates.py"""
import contextlib
import glob
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from unittest import mock

TOP = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
FILE = next(p for p in (os.path.join(TOP, *way, "updates.py") for way in ((), ("lib",), ("tool",))) if os.path.isfile(p))
sys.dont_write_bytecode = True


def load(path=FILE):
    spec = importlib.util.spec_from_file_location("updates", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Updates(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.home, True)
        clean = {k: v for k, v in os.environ.items() if k not in ("CODEX_HOME", "CLAUDE_CONFIG_DIR", *load().SWITCHES)}
        for patch in (mock.patch.dict(os.environ, {**clean, "HOME": self.home, "USERPROFILE": self.home, "XDG_CACHE_HOME": self.home}, clear=True),):
            patch.start()
            self.addCleanup(patch.stop)
        self.u = load()
        self.name, self.version = self.u.manifest()

    def said(self):
        """What the hook prints, and whether it went to ask."""
        out = io.StringIO()
        with mock.patch.object(self.u.subprocess, "Popen") as asked, contextlib.redirect_stdout(out):
            self.u.main("hook")
        return out.getvalue(), asked.called

    def test_versions(self):
        for a, b, is_newer in (("1.10.0", "1.9.9", True), ("1.2", "1.2.0", False), ("2", "1.9", True), ("1.0.0", "1.0.0", False), ("0.9", "1.0", False),
                               ("9; rm -rf", "1.0", False), (None, "1.0", False), ("9.9\n", "1.0", False)):
            self.assertEqual(self.u.newer(a, b), is_newer, (a, b))

    def test_the_hook_asks_and_tells_once_a_day(self):
        self.assertEqual(self.said(), ("", True))
        self.assertEqual(self.said(), ("", False))
        self.u.remember(self.name, latest="99.0.0")
        text, asked = self.said()
        self.assertIn("%s 99.0.0 is out (you have %s)" % (self.name, self.version), json.loads(text)["systemMessage"])
        self.assertEqual((asked, self.said()), (False, ("", False)))
        self.u.remember(self.name, asked=time.time() - 90000, told=time.time() - 90000)
        self.assertEqual([bool(x) for x in self.said()], [True, True])
        self.u.remember(self.name, latest=self.version, told=0)
        self.assertEqual(self.said()[0], "")

    def test_the_switches(self):
        self.u.remember(self.name, latest="99.0.0")
        for switch in self.u.SWITCHES:
            with mock.patch.dict(os.environ, {switch: "1"}):
                self.assertEqual(self.said(), ("", False), switch)

    def test_a_broken_memory_is_no_trouble(self):
        os.makedirs(os.path.dirname(self.u.memory(self.name)), exist_ok=True)
        for broken in ("", "[]", '{"asked": "x", "told": null, "latest": 7}'):
            with open(self.u.memory(self.name), "w") as f:
                f.write(broken)
            self.assertEqual(self.said(), ("", True), broken)

    def test_the_program_that_installed_it_updates_it(self):
        home, name = self.home.replace("\\", "/"), self.name
        for root, who, first, more in (
                (home + "/.claude/plugins/cache/a/a/1.0.0", "claude", "claude plugin marketplace update " + name, {}),
                (home + "/.claude-work/plugins/cache/a/a/1.0.0", "claude", "claude plugin marketplace update " + name, {"CLAUDE_CONFIG_DIR": home + "/.claude-work"}),
                (home + "/.codex/plugins/cache/a/a/1.0.0", "codex", "codex plugin marketplace upgrade " + name, {}),
                (home + "/.hermes/plugins/a", "hermes", "hermes plugins update " + name, {}),
                (home + "/code/a", "git", "git -C %s/code/a pull --ff-only" % home, {})):
            with mock.patch.object(self.u, "ROOT", root), mock.patch.object(self.u, "manifest", lambda: (name, "1.0.0")):
                found = self.u.installer()
            self.assertEqual((found[0], " ".join(found[1][0]), found[2]), (who, first, more))

    def test_update(self):
        done = mock.Mock(returncode=0)
        with mock.patch.object(self.u.subprocess, "run", return_value=done) as run:
            with mock.patch.object(self.u, "ask", return_value=self.version):
                self.assertIn("is the newest", self.u.update())
            self.assertFalse(run.called)
            with mock.patch.object(self.u, "ask", return_value="99.0.0"):
                self.assertIn("-> 99.0.0", self.u.update())
                done.returncode = 1
                with self.assertRaises(SystemExit):
                    self.u.update()

    def test_the_hook_of_claude_code_starts_it(self):
        with open(os.path.join(TOP, "hooks", "hooks.json"), encoding="utf-8") as f:
            starts = json.load(f)["hooks"]["SessionStart"]
        way = os.path.relpath(FILE, TOP).replace(os.sep, "/")
        found = [h for s in starts for h in s["hooks"] if way in h["command"]]
        self.assertEqual(len(found), 1)
        self.assertNotIn("async", found[0], "what an async hook says is not shown at the start")
        self.assertEqual(glob.glob(os.path.join(TOP, "**", "updates.py"), recursive=True), [FILE])


if __name__ == "__main__":
    unittest.main()
