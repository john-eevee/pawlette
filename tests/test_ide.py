import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class IDETests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix=".ide-test-", dir=ROOT)
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.tools = self.home / "tools"
        self.tools.mkdir()
        self.log = self.home / "calls"
        self.env = dict(os.environ, HOME=str(self.home), XDG_CONFIG_HOME=str(self.home / "config"),
                        XDG_STATE_HOME=str(self.home / "state"), IDE_BIN_DIR=str(self.home / "bin"),
                        PATH=f"{self.tools}:{os.environ['PATH']}", CALLS=str(self.log),
                        ZELLIJ="", ZELLIJ_SESSION_NAME="", IDE_TEST_SESSIONS="")
        self.stub("zellij", """
import json, os, sys
with open(os.environ['CALLS'], 'a') as log:
    print(json.dumps([os.getcwd(), *sys.argv[1:]]), file=log)
args = sys.argv[3:] if sys.argv[1] == '--session' else sys.argv[1:]
if args == ['--version']:
    print('test version')
if args[0] == 'list-sessions':
    print(os.environ['IDE_TEST_SESSIONS'])
if args[:2] == ['action', 'list-panes']:
    print(os.environ.get("IDE_TEST_PANES", '[{"id": 7, "title": "IDE Git", "is_plugin": false}]'))
""")
        self.stub("fzf", "import sys\nif '--version' in sys.argv: print('test version')\nelse: raise SystemExit(130)")
        for name in ("nvim", "node", "vtsls", "tree-sitter", "lazygit", "rg", "fd", "zoxide", "btop", "yazi", "atac", "sqlit", "lazydocker"):
            self.stub(name, "print('test version')")
        self.stub("mise", """
import json, os, sys
if sys.argv[1] == 'exec':
    if os.environ.get("IDE_TEST_NVIM_PROFILE") and os.environ.get("NVIM_APPNAME") != "pawlette/nvim":
        raise SystemExit("Missing Pawlette Neovim profile")
    with open(os.environ['CALLS'], 'a') as log:
        print(json.dumps([os.getcwd(), *sys.argv[1:]]), file=log)
if sys.argv[1:] == ['tasks', 'ls', '--all', '--json']:
    print(os.environ.get('IDE_TEST_TASKS', '[]'))
else:
    print('test mise')
""")
        self.project = self.home / "one" / "same name"
        self.project.mkdir(parents=True)
        self.other = self.home / "two" / "same name"
        self.other.mkdir(parents=True)

    def stub(self, name, script):
        path = self.tools / name
        path.write_text("#!/usr/bin/env python3\n" + script)
        path.chmod(0o755)

    def invoke(self, *args, expected=0, executable="bin/ide"):
        result = subprocess.run([str(ROOT / executable), *map(str, args)], env=self.env,
                                cwd=self.home, text=True, input="\n", capture_output=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def calls(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def session(self):
        return self.calls()[-1][-1]

    def test_register_and_reopen(self):
        self.invoke(self.project)
        session = self.session()
        self.env["IDE_TEST_SESSIONS"] = f"{session} [Created 1s ago]"
        self.invoke(self.project)
        self.assertEqual(self.calls()[-1][-2:], ["attach", session])
        self.assertEqual(self.invoke("list").count(str(self.project)), 1)
        self.assertIn("active", self.invoke("list"))

    def test_same_name_and_rename(self):
        self.invoke(self.project)
        first = self.session()
        self.invoke(self.other)
        self.assertNotEqual(first, self.session())
        self.invoke("rename", "same name", "Ambiguous", expected=1)
        self.invoke("rename", self.project, "First project")
        self.assertIn("First project", self.invoke("list"))

    def test_moved_project_can_be_removed(self):
        self.invoke(self.project)
        self.project.rename(self.project.with_name("moved"))
        self.assertIn("missing", self.invoke("list"))
        self.invoke(self.project, expected=1)
        self.invoke("remove", self.project)
        self.assertNotIn(str(self.project), self.invoke("list"))

    def test_picker_cancellation(self):
        self.invoke()
        self.assertTrue(all(call[1] == "list-sessions" for call in self.calls()))

    def test_project_picker_style_preserves_selection(self):
        self.invoke(self.project)
        self.invoke(self.other)
        self.env.pop("NO_COLOR", None)
        self.stub("fzf", """
import sys
if '--pointer=♥' not in sys.argv or not any(arg.startswith('--color=') for arg in sys.argv):
    raise SystemExit(3)
if sys.argv[sys.argv.index('--prompt') + 1] != '✿ Pawlette Project > ':
    raise SystemExit(3)
rows = sys.stdin.readlines()
print(rows[1], end='')
""")
        self.invoke()
        self.assertEqual(self.calls()[-1][0], str(self.project))

    def test_switch_inside_and_same_session(self):
        self.env.update(ZELLIJ="0", ZELLIJ_SESSION_NAME="outside")
        self.invoke(self.project)
        action = self.calls()[-1][2:]
        self.assertEqual(action[1:3], ["action", "switch-session"])
        self.assertEqual(action[action.index("--cwd") + 1], str(self.project))
        self.env["ZELLIJ_SESSION_NAME"] = action[3]
        self.env["IDE_TEST_PANES"] = json.dumps([
            {"id": 4, "title": "IDE Editor", "is_plugin": False},
        ])
        self.invoke(self.project)
        self.assertEqual(self.calls()[-1][3:], ["action", "focus-pane-id", "terminal_4"])

    def test_restorable_session(self):
        self.invoke(self.project)
        session = self.session()
        self.env["IDE_TEST_SESSIONS"] = f"{session} [Created 1s ago] (EXITED)"
        self.assertIn("restorable", self.invoke("list"))
        self.invoke(self.project)
        self.assertEqual(self.calls()[-1][-2:], ["attach", session])

    def test_focus_existing_app(self):
        self.invoke(self.project)
        self.env["ZELLIJ_SESSION_NAME"] = self.session()
        self.invoke("app", "git")
        self.assertEqual(self.calls()[-1][3:], ["action", "focus-pane-id", "terminal_7"])

    def test_application_picker_opens_tab(self):
        self.env["ZELLIJ_SESSION_NAME"] = "ide-example"
        self.env["IDE_TEST_PANES"] = "[]"
        self.stub("fzf", "import sys\nprint(sys.stdin.readline(), end='')")
        self.invoke("apps")
        self.assertIn("new-tab", self.calls()[-1])
        self.assertIn("IDE Git", " ".join(self.calls()[-1]))

    def test_task_runs_focus_rerun_and_cancel(self):
        self.env["ZELLIJ_SESSION_NAME"] = "ide-example"
        self.env["IDE_TEST_PANES"] = json.dumps([
            {"id": 7, "title": "IDE Git", "is_plugin": False},
            {"id": 8, "title": "Task: build", "is_plugin": False, "exited": True, "exit_status": 1},
            {"id": 9, "title": "Task: dev", "is_plugin": False, "exited": False},
        ])
        self.stub("fzf", """
import os, sys
rows = sys.stdin.readlines()
assert len(rows) == 2 and "Running" in rows[0] and "Failed" in rows[1]
assert "dump-screen" in " ".join(sys.argv)
key, index = os.environ['IDE_TEST_PICK'].split(':')
if key == "cancel":
    raise SystemExit(130)
print(key)
print(rows[int(index)], end='')
""")
        for selection, expected in (
            (":0", [["focus-pane-id", "terminal_9"]]),
            ("ctrl-r:1", [["focus-pane-id", "terminal_8"], ["list-panes", "--json"], ["send-keys", "--pane-id", "terminal_8", "Enter"]]),
            ("ctrl-r:0", []),
            ("cancel:0", []),
        ):
            with self.subTest(selection=selection):
                self.env["IDE_TEST_PICK"] = selection
                before = len(self.calls()) if self.log.exists() else 0
                output = self.invoke("runs")
                if selection == "ctrl-r:0":
                    self.assertIn("already running", output)
                self.assertEqual([call[4:] for call in self.calls()[before + 1:]], expected)

    def test_codex_uses_project_environment(self):
        self.invoke(self.project)
        self.env["ZELLIJ_SESSION_NAME"] = self.session()
        self.invoke("_application", "codex")
        self.assertEqual(self.calls()[-1], [str(self.project), "exec", "--", "codex",
                                            "-c", 'tui.theme="catppuccin-mocha"'])

    def test_task_picker_selects_qualified_monorepo_task(self):
        name = "//tenants/demo:app:development"
        self.env["IDE_TEST_TASKS"] = json.dumps([{"name": name, "description": "Run demo"}])
        self.stub("fzf", "import sys\nprint(sys.stdin.readline(), end='')")
        self.env["ZELLIJ_SESSION_NAME"] = "ide-example"
        self.invoke("tasks")
        self.assertEqual(self.calls()[-1][-2:], ["_task", name])

    def test_no_tasks_and_optional_tool(self):
        self.assertIn("No mise tasks", self.invoke("tasks"))
        self.assertIn("No mise task named", self.invoke("task", "lint", expected=1))
        config = self.home / "config/pawlette/ide.toml"
        config.parent.mkdir(parents=True)
        config.write_text('[applications]\nhttp = "pawlette-test-missing-http"\n')
        self.assertIn("pawlette-test-missing-http (optional): missing", self.invoke("doctor"))

    def test_default_editor_uses_pawlette_neovim_profile(self):
        self.env["IDE_TEST_NVIM_PROFILE"] = "1"
        self.invoke("edit")
        self.assertEqual(self.calls()[-1], [str(self.home), "exec", "--", "nvim"])

    def test_editor_preference_preserves_arguments_and_project_cwd(self):
        self.invoke(self.project)
        self.env["ZELLIJ_SESSION_NAME"] = self.session()
        config = self.home / "config/pawlette/ide.toml"
        config.parent.mkdir(parents=True)
        config.write_text('[editor]\ncommand = "nvim"\n')
        file = self.project / "file with spaces"
        self.invoke("edit", file)
        self.assertEqual(self.calls()[-1], [str(self.project), "exec", "--", "nvim", str(file)])

    def test_setup_preserves_an_existing_launcher(self):
        target = self.home / "bin/ide"
        target.parent.mkdir()
        target.write_text("existing launcher")
        self.invoke(executable="bin/setup", expected=1)
        self.invoke(executable="bin/uninstall")
        self.assertEqual(target.read_text(), "existing launcher")

    def test_setup_links_configuration_to_checkout(self):
        self.invoke(executable="bin/setup")
        self.invoke(executable="bin/setup")
        for relative in ("ide.toml", "zellij/config.kdl", "zellij/minimal.kdl", "nvim/init.lua"):
            target = self.home / "config/pawlette" / relative
            self.assertTrue(target.is_symlink(), target)
            self.assertEqual(target.resolve(), ROOT / "config" / relative)

    def test_setup_installs_apps_and_links_global_mise_config(self):
        self.invoke(executable="bin/setup")
        manifest = json.loads((self.home / "state/pawlette/tools.json").read_text())
        for name in ("yazi", "atac", "sqlit", "lazydocker"):
            self.assertIn(name, manifest)
        fragment = self.home / "config/mise/conf.d/pawlette.toml"
        self.assertTrue(fragment.is_symlink())
        self.assertEqual(fragment.resolve(), ROOT / "config/mise/pawlette.toml")

    def test_setup_preserves_existing_global_mise_fragment(self):
        fragment = self.home / "config/mise/conf.d/pawlette.toml"
        fragment.parent.mkdir(parents=True)
        fragment.write_text('[tools]\nfzf = "existing"\n')
        self.invoke(executable="bin/setup")
        self.assertEqual(fragment.read_text(), '[tools]\nfzf = "existing"\n')
        self.assertFalse(fragment.is_symlink())

    def test_setup_preserves_existing_zellij_override(self):
        override = self.home / "config/pawlette/zellij/config.kdl"
        override.parent.mkdir(parents=True)
        override.write_text('pane_frames true\n')
        self.invoke(executable="bin/setup")
        self.assertFalse(override.is_symlink())
        self.assertEqual(override.read_text(), 'pane_frames true\n')
        self.assertTrue(override.with_name("minimal.kdl").is_symlink())

    def test_repeated_install_preserves_config(self):
        config = self.home / "config/pawlette/ide.toml"
        config.parent.mkdir(parents=True)
        config.write_text('[editor]\ncommand = "nvim -u NONE"\n')
        self.invoke(executable="bin/setup")
        self.invoke(executable="bin/setup")
        self.assertEqual(config.read_text(), '[editor]\ncommand = "nvim -u NONE"\n')
        self.assertEqual((self.home / "bin/ide").resolve(), ROOT / "bin/ide")
        self.invoke(executable="bin/uninstall")
        self.assertTrue(config.is_file())
        self.assertFalse((self.home / "bin/ide").exists())


if __name__ == "__main__":
    unittest.main()
