"""Saved terminal commands: validation and the owner-only file in STATE_DIR."""
import json
import os
import stat
import tempfile
import threading
import unittest
from pathlib import Path

from tests.helpers import load_built_python

sa = load_built_python()


def item(name="List", command="ls -la"):
    return {"name": name, "command": command}


class ValidationTests(unittest.TestCase):
    def bad(self, commands, words):
        with self.assertRaises(sa.TerminalError) as ctx:
            sa.check_commands(commands)
        self.assertEqual((ctx.exception.status, ctx.exception.code), (400, "bad_request"))
        self.assertIn(words, ctx.exception.message)

    def test_good_lists_pass_unchanged(self):
        self.assertEqual(sa.check_commands([]), [])
        good = [item(), item("Tabs", "printf 'a\tb'"), item("x" * 60, "y" * 2000),
                item("Svenska åäö", "echo 'ünïcödé ✓'")]
        self.assertEqual(sa.check_commands(good), good)

    def test_count_and_lengths(self):
        self.assertEqual(len(sa.check_commands([item()] * 50)), 50)
        self.bad([item()] * 51, "50")
        self.bad([item("x" * 61)], "60")
        self.bad([item(command="y" * 2001)], "2000")
        self.bad([item("")], "name")
        self.bad([item("   ")], "name")
        self.bad([item(command="")], "command")

    def test_control_characters_except_tab(self):
        for ch in ("\n", "\r", "\x00", "\x03", "\x1b", "\x7f", "\x85", "\x9b"):
            self.bad([item(command="ls" + ch)], "control")
            self.bad([item(name="a" + ch)], "control")

    def test_shapes(self):
        for commands in (None, {}, "ls", [None], [["ls"]], [{"name": "a"}],
                         [{"name": 1, "command": "ls"}], [{"name": "a", "command": ["ls"]}],
                         [{"name": "a", "command": "ls", "extra": 1}]):
            with self.assertRaises(sa.TerminalError, msg=repr(commands)):
                sa.check_commands(commands)


class StoreTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name) / "state"
        self.store = sa.CommandStore(self.state)
        self.path = self.state / "terminal-commands.json"

    def test_empty_until_saved(self):
        self.assertEqual(self.store.read(), {"version": 0, "commands": []})
        self.assertFalse(self.state.exists())

    def test_save_bumps_the_version_and_writes_owner_only(self):
        saved = self.store.replace(0, [item()])
        self.assertEqual(saved, {"version": 1, "commands": [item()]})
        self.assertEqual(self.store.read(), saved)
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(os.stat(self.state).st_mode), 0o700)
        self.assertEqual(json.loads(self.path.read_text())["commands"], [item()])
        self.assertEqual(self.store.replace(1, [])["version"], 2)
        # no temp files left behind
        self.assertEqual(sorted(p.name for p in self.state.iterdir()), ["terminal-commands.json"])
        # a new store (a restart) reads the same
        self.assertEqual(sa.CommandStore(self.state).read(), {"version": 2, "commands": []})

    def test_a_stale_version_is_refused(self):
        self.store.replace(0, [item()])
        for version in (0, 2, 99):
            with self.assertRaises(sa.TerminalError) as ctx:
                self.store.replace(version, [])
            self.assertEqual((ctx.exception.status, ctx.exception.code), (409, "stale"))
        self.assertEqual(self.store.read()["commands"], [item()])

    def test_bad_lists_are_refused_before_anything_is_written(self):
        with self.assertRaises(sa.TerminalError):
            self.store.replace(0, [item(command="rm\n")])
        self.assertFalse(self.path.exists())

    def test_only_one_of_two_racing_saves_wins(self):
        results = []

        def save(n):
            try:
                self.store.replace(0, [item(str(n))])
                results.append("ok")
            except sa.TerminalError as exc:
                results.append(exc.code)

        threads = [threading.Thread(target=save, args=(n,)) for n in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(sorted(results), ["ok"] + ["stale"] * 7)

    def test_a_damaged_file_reads_as_empty_and_can_be_replaced(self):
        self.state.mkdir(mode=0o700)
        for text in ("not json", "[]", '{"version": "x", "commands": []}',
                     '{"version": 3, "commands": [{"name": "a", "command": "b\\n"}]}'):
            self.path.write_text(text)
            os.chmod(self.path, 0o600)
            self.assertEqual(self.store.read()["commands"], [], text)
        self.path.write_text('{"version": 3, "commands": [{"name": "a", "command": "b"}]}')
        self.assertEqual(self.store.read(), {"version": 3, "commands": [item("a", "b")]})
        self.assertEqual(self.store.replace(3, [])["version"], 4)

    @unittest.skipUnless(hasattr(os, "O_NOFOLLOW"), "needs O_NOFOLLOW")
    def test_a_link_in_place_of_the_file_is_not_followed(self):
        self.state.mkdir(mode=0o700)
        target = self.state / "elsewhere.json"
        target.write_text('{"version": 5, "commands": [{"name": "a", "command": "b"}]}')
        os.symlink(str(target), str(self.path))
        self.assertEqual(self.store.read(), {"version": 0, "commands": []})
        self.store.replace(0, [item()])
        self.assertFalse(self.path.is_symlink())  # replaced, not written through
        self.assertIn('"version": 5', target.read_text())

    def test_an_unwritable_state_folder_is_a_clear_error(self):
        self.state.write_text("a file where the folder should be")
        with self.assertRaises(sa.TerminalError) as ctx:
            self.store.replace(0, [item()])
        self.assertEqual((ctx.exception.status, ctx.exception.code), (500, "save_failed"))
        self.assertIn(str(self.state), ctx.exception.message)


if __name__ == "__main__":
    unittest.main()
