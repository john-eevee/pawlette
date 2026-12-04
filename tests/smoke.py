"""Exercise the pinned tools in a real Linux pseudoterminal."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import pty
import sqlite3
import struct
import subprocess
import tempfile
import termios
import fcntl
import threading
import time

ROOT = Path(__file__).resolve().parents[1]


def wait_for(probe, label):
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        result = probe()
        if result:
            return result
        time.sleep(0.15)
    raise AssertionError(f"Timed out waiting for {label}")


def check_extra_clients(env, tools, base):
    sqlit = tools["sqlit"]
    db = base / "example.sqlite"
    with sqlite3.connect(db) as connection:
        connection.execute("CREATE TABLE example(value)")
        connection.execute("INSERT INTO example VALUES (42)")
    subprocess.run([sqlit, "connections", "add", "sqlite", "--name", "Example",
                    "--file-path", db], env=env, check=True, timeout=15)
    response = subprocess.check_output([sqlit, "query", "-c", "Example", "-q",
                    "SELECT value FROM example", "--format", "json"], env=env, timeout=15)
    assert json.loads(response) == [{"value": 42}]

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"pawlette-response")

        def log_message(self, *_args):
            pass

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            response = subprocess.check_output([tools["atac"], "try", "--url",
                        f"http://127.0.0.1:{server.server_port}/"], env=env, timeout=15)
            assert b"pawlette-response" in response
        finally:
            server.shutdown()
            thread.join()


def main():
    with tempfile.TemporaryDirectory(prefix=".ide-smoke-", dir=ROOT) as directory:
        base = Path(directory)
        directory_fd = os.open(base, os.O_RDONLY | os.O_DIRECTORY)
        socket_dir = f"/proc/{os.getpid()}/fd/{directory_fd}/sock"
        home = base / "home"
        home.mkdir()
        env = dict(os.environ, HOME=str(home), SHELL="/bin/bash", TERM="xterm-256color",
                   XDG_CONFIG_HOME=str(base / "config"), XDG_STATE_HOME=str(base / "state"),
                   XDG_CACHE_HOME=str(base / "cache"), XDG_DATA_HOME=str(base / "data"),
                   ZELLIJ_SOCKET_DIR=socket_dir, IDE_BIN_DIR=str(base / "bin"),
                   MISE_DATA_DIR=os.environ.get("MISE_DATA_DIR", str(Path.home() / ".local/share/mise")),
                   MISE_CEILING_PATHS=str(base), PATH=f"{base / 'bin'}:{os.environ['PATH']}")
        for key in ("ZELLIJ", "ZELLIJ_SESSION_NAME", "ZELLIJ_CONFIG_FILE", "ZELLIJ_CONFIG_DIR", "TMUX"):
            env.pop(key, None)
        ide = str(base / "bin/ide")
        extras = os.environ.get("IDE_SMOKE_EXTRAS") == "1"
        for script in ("setup", "setup"):
            subprocess.run([ROOT / "bin" / script], env=env, check=True)
        if extras:
            subprocess.run([ROOT / "bin/setup", "--extras"], env=env, check=True)
        subprocess.run([ide, "doctor"], env=env, check=True)
        tool_paths = json.loads((base / "state/pawlette/tools.json").read_text())
        check_editor = base / "check-editor.lua"
        check_editor.write_text("""
local root = vim.uv.cwd() .. "/nested Dart project"
local ok, err = pcall(function()
    vim.bo.modified = false
    assert(not vim.api.nvim_eval_statusline(vim.o.statusline, {}).str:find("%[%+%]"),
           "Clean file must not show the modified indicator")
    vim.bo.modified = true
    assert(vim.api.nvim_eval_statusline(vim.o.statusline, {}).str:find("%[%+%]"),
           "Modified file must show [+] in the status line")
    vim.bo.modified = false
    assert(vim.lsp.is_enabled("dartls"), "Dart LSP should be enabled when mise is available")
    local original = vim.lsp.rpc.start
    local started
    vim.lsp.rpc.start = function(cmd, _, opts)
        started = vim.deep_equal(cmd, {
            "mise", "x", "-C", root, "--", "dart", "language-server", "--protocol=lsp",
        }) and opts.cwd == root
    end
    vim.lsp.config.dartls.cmd({}, { root_dir = root })
    vim.lsp.rpc.start = original
    assert(started, "Dart LSP must resolve the SDK at its project root")

    assert(type(vim.fn.maparg("<Space>fy", "n", false, true).callback) == "function",
           "Missing in-editor Yazi shortcut")

    local pick = require("mini.pick")
    for key, name in pairs({ c = "commands", k = "keymaps", r = "registers", p = "registry" }) do
        assert(type(pick.registry[name]) == "function", "Missing picker: " .. name)
        assert(type(vim.fn.maparg("<Space>p" .. key, "n", false, true).callback) == "function",
               "Missing picker shortcut: " .. name)
    end
end)
if not ok then
    print(err)
    vim.cmd.cquit()
end
""")
        subprocess.run([tool_paths["nvim"], "--headless", "-c", f"luafile {check_editor}", "-c", "qa!"],
                       env=dict(env, NVIM_APPNAME="pawlette/nvim"), check=True, timeout=60)
        zellij = tool_paths["zellij"]
        if extras:
            check_extra_clients(env, tool_paths, base)
        project = base / "first project"
        other = base / "other project"
        for path in (project, other):
            path.mkdir()
            subprocess.run(["git", "init", "--quiet", path], check=True)
        if extras:
            browse = project / "browse"
            browse.mkdir()
            (browse / "a.txt").write_text("First file\n")
            (browse / "b.txt").write_text("Opened from Yazi in the same Neovim pane\n")
        task_config = project / "mise.toml"
        task_config.write_text("""[env]
IDE_SMOKE_VALUE = "project env"

[tasks.build]
description = "Exercise environment and arguments"
run = 'printf "%s\\n" "$IDE_SMOKE_VALUE" > task-env; printf "%s\\n" "$@" > task-args'

[tasks.watch]
run = "echo active-task-output; sleep 45"
""")
        subprocess.run([tool_paths["mise"], "trust", str(task_config)], cwd=project, env=env, check=True)

        codex = base / "codex-fixture"
        codex.write_text('#!/bin/sh\nprintf "%s\\n" "$IDE_SMOKE_VALUE" > codex-env\nread -r line\n')
        codex.chmod(0o755)
        preferences = base / "config/pawlette/ide.toml"
        defaults = preferences.read_text()
        preferences.unlink()
        preferences.write_text(f"{defaults}\n[applications]\ncodex = {json.dumps(str(codex))}\n")

        def cli(*args):
            return subprocess.run([zellij, *args], env=env, text=True,
                                  capture_output=True, timeout=5)

        def registry():
            return json.loads((base / "state/pawlette/projects.json").read_text())

        def panes(session):
            result = cli("--session", session, "action", "list-panes", "--json")
            return json.loads(result.stdout) if result.returncode == 0 and result.stdout.strip() else []

        def send(data):
            os.write(master, data)

        def output_reader(fd, output):
            try:
                while data := os.read(fd, 65536):
                    output.extend(data)
            except OSError:
                pass

        clients = []
        output = bytearray()

        def launch(*args):
            master, slave = pty.openpty()
            fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 36, 120, 0, 0))
            proc = subprocess.Popen(["setsid", "--ctty", ide, *args], cwd=base, env=env, stdin=slave,
                                    stdout=slave, stderr=slave)
            os.close(slave)
            threading.Thread(target=output_reader, args=(master, output), daemon=True).start()
            clients.append((master, proc))
            return master

        def pane_title(session, title):
            return next((pane for pane in panes(session) if pane["title"] == title), None)

        def show_help(session):
            start = len(output)
            send(b"\x02")
            wait_for(lambda: b"NORMAL" in output[start:], "leader corner hint")
            send(b"?")
            helper = wait_for(lambda: pane_title(session, "IDE Shortcuts"), "shortcut help pane")
            wait_for(lambda: "m   Pane mode" in cli(
                     "--session", session, "action", "dump-screen", "-p", str(helper["id"])).stdout,
                     "shortcut help contents")
            send(b"\r")

        try:
            master = launch(str(project))
            wait_for(lambda: (base / "state/pawlette/projects.json").exists(), "registry")
            first = registry()[str(project)]["workspace"]
            wait_for(lambda: pane_title(first, "IDE Editor"), "editor")
            editor = pane_title(first, "IDE Editor")
            wait_for(lambda: b"Editor" in output, "visible tab bar")
            def editor_screen():
                return cli("--session", first, "action", "dump-screen", "-p", str(editor["id"])).stdout

            wait_for(lambda: "NVIM" in editor_screen() or "[No Name]" in editor_screen(), "Neovim startup")
            start = len(output)
            send(b"\x02m")
            wait_for(lambda: b"PANE" in output[start:], "pane mode before selecting shell")
            send(b"\x1b[B")
            wait_for(lambda: pane_title(first, "IDE Shell")["is_focused"], "shell focus")
            cli("--session", first, "action", "switch-mode", "locked").check_returncode()
            shell = pane_title(first, "IDE Shell")
            cli("--session", first, "action", "write-chars", "-p", str(shell["id"]), "ide .\r").check_returncode()
            wait_for(lambda: pane_title(first, "IDE Editor")["is_focused"], "ide . returns to the project editor")
            send(b":echo $NVIM_APPNAME\r")
            wait_for(lambda: "pawlette/nvim" in editor_screen(), "Pawlette Neovim profile")
            send(b" ff")
            wait_for(lambda: "mise.toml" in editor_screen(), "Neovim file picker")
            send(b"\x1b")
            wait_for(lambda: "mise.toml" not in editor_screen(), "close Neovim file picker")
            if extras:
                send(b":edit browse/a.txt\r")
                wait_for(lambda: "First file" in editor_screen(), "open Yazi fixture")
                start = len(output)
                send(b" fy")

                def yazi_ready():
                    nonlocal start
                    if "b.txt" in editor_screen():
                        return True
                    prompt = output.find(b"Press ENTER", start)
                    if prompt >= 0:
                        start = prompt + len(b"Press ENTER")
                        send(b"\r")
                    return False

                wait_for(yazi_ready, "Yazi opens in Neovim")
                send(b"j\r")
                wait_for(lambda: "Opened from Yazi in the same Neovim pane" in editor_screen(),
                         "Yazi opens the selected file in the existing Neovim pane")
            start = len(output)
            send(b"\x02a")
            wait_for(lambda: b"Application >" in output[start:], "application picker")
            send(b"Git\r")
            git_tab = wait_for(lambda: pane_title(first, "IDE Git"), "Git tab")
            assert git_tab["tab_position"] != editor["tab_position"]
            wait_for(lambda: b"Git" in output[start:], "Git listed in tab bar")
            send(b"\x021")
            wait_for(lambda: pane_title(first, "IDE Editor")["is_focused"], "editor after Git tab")
            send(b"\x022")
            git = wait_for(lambda: pane_title(first, "IDE Git"), "Lazygit shortcut")
            send(b"\x022")
            time.sleep(0.6)
            assert [p["id"] for p in panes(first) if p["title"] == "IDE Git"] == [git["id"]]
            send(b"\x021")
            time.sleep(0.3)
            assert pane_title(first, "IDE Editor")["is_focused"]
            start = len(output)
            send(b"\x02m")
            wait_for(lambda: b"PANE" in output[start:], "pane mode corner hint")
            send(b"w")
            wait_for(lambda: pane_title(first, "IDE Git")["is_focused"], "leader m w reopens hidden Git pane")
            send(b"\x021")
            wait_for(lambda: pane_title(first, "IDE Editor")["is_focused"], "editor focus")
            if extras:
                for key, title in ((b"3", "Database"), (b"4", "HTTP"), (b"5", "Files")):
                    send(b"\x02" + key)
                    wait_for(lambda: pane_title(first, f"IDE {title}"), title)
                    send(b"\x021")
                    wait_for(lambda: pane_title(first, "IDE Editor")["is_focused"], "editor focus")
            send(b"\x027")
            codex_pane = wait_for(lambda: pane_title(first, "IDE Codex"), "Codex shortcut")
            wait_for(lambda: (project / "codex-env").is_file(), "Codex project environment")
            assert (project / "codex-env").read_text().strip() == "project env"
            send(b"\x021")
            wait_for(lambda: pane_title(first, "IDE Editor")["is_focused"], "editor focus from Codex")
            send(b"\x027")
            wait_for(lambda: (pane_title(first, "IDE Codex") or {}).get("is_focused"), "focus Codex")
            assert [p["id"] for p in panes(first) if p["title"] == "IDE Codex"] == [codex_pane["id"]]
            send(b"\r")
            wait_for(lambda: pane_title(first, "IDE Codex") is None, "Codex pane closes")
            show_help(first)
            env_inside = dict(env, ZELLIJ_SESSION_NAME=first, ZELLIJ="0")
            subprocess.run([ide, "task", "--mode", "background", "build", "two words", "--flag"],
                           cwd=other, env=env_inside, check=True)
            wait_for(lambda: (project / "task-args").is_file(), "background task")
            assert (project / "task-env").read_text().strip() == "project env"
            assert (project / "task-args").read_text().splitlines() == ["two words", "--flag"]
            task = wait_for(lambda: next((p for p in panes(first)
                            if p["title"] == "Task: build" and p["exited"]), None), "task exit")
            assert task["exit_status"] == 0
            # The floating panel can be opened and dismissed without closing any task pane.
            def open_runs():
                send(b"\x02P")
                panel = wait_for(lambda: pane_title(first, "IDE Task Runs"), "task runs panel")
                wait_for(lambda: "Task runs >" in cli(
                         "--session", first, "action", "dump-screen", "-p", str(panel["id"])).stdout,
                         "task runs picker")
                return panel

            open_runs()
            send(b"\x1b")
            wait_for(lambda: pane_title(first, "IDE Task Runs") is None, "task panel closes")
            assert any(item["id"] == task["id"] for item in panes(first))

            (project / "task-args").write_text("waiting for rerun")
            open_runs()
            send(b"build")
            send(b"\x12")
            wait_for(lambda: (project / "task-args").read_text().splitlines() == ["two words", "--flag"],
                     "task reruns with original arguments")
            wait_for(lambda: pane_title(first, "IDE Task Runs") is None, "rerun panel closes")
            subprocess.run([ide, "task", "watch"], cwd=project, env=env_inside, check=True)
            watch = wait_for(lambda: pane_title(first, "Task: watch"), "running watch task")
            send(b"\x021")
            wait_for(lambda: pane_title(first, "IDE Editor")["is_focused"], "hide the task")
            panel = open_runs()
            send(b"watch")
            wait_for(lambda: "active-task-output" in cli(
                     "--session", first, "action", "dump-screen", "-p", str(panel["id"])).stdout,
                     "running task log preview")
            send(b"\x1b")
            wait_for(lambda: pane_title(first, "IDE Task Runs") is None, "dismiss running task panel")
            assert not pane_title(first, "Task: watch")["exited"]

            open_runs()
            send(b"watch\r")
            wait_for(lambda: pane_title(first, "Task: watch")["is_focused"], "focus the hidden task")
            assert pane_title(first, "Task: watch")["id"] == watch["id"]
            send(b"\x02p")
            wait_for(lambda: b"Task >" in output and b"Exercise environment" in output, "task picker")
            send(b"build\r")
            wait_for(lambda: b"Task arguments" in output, "arguments prompt")
            send(b"palette-argument\r")
            wait_for(lambda: "palette-argument" in (project / "task-args").read_text(), "task from palette")
            send(b"\x02o")
            wait_for(lambda: b"Pawlette Project >" in output, "project picker")
            send(b"Open a new directory\r")
            wait_for(lambda: b"Directory >" in output, "directory prompt")
            send(str(other).encode() + b"\r")
            second = wait_for(lambda: registry().get(str(other)), "second registry entry")["workspace"]
            wait_for(lambda: pane_title(second, "IDE Editor"), "switched project editor")
            assert pane_title(second, "IDE Editor")["pane_cwd"] == str(other)
            show_help(second)
            before = len(output)
            master = launch(str(project))
            wait_for(lambda: len(output) > before, "attached client render")
            assert pane_title(first, "IDE Git")["id"] == git["id"]
            cli("--session", second, "action", "save-session").check_returncode()
            wait_for(lambda: any(str(other) in path.read_text() and "IDE Editor" in path.read_text()
                                 for path in base.rglob("session-layout.kdl")),
                     "saved layout on disk")
            cli("kill-session", second).check_returncode()
            wait_for(lambda: any(second in line and "EXITED" in line
                                 for line in cli("list-sessions", "--no-formatting").stdout.splitlines()),
                     "restorable session")
            listing = subprocess.check_output([ide, "list"], env=env, text=True)
            assert "[restorable] other project" in listing
            master = launch(str(other))
            wait_for(lambda: pane_title(second, "IDE Editor"), "resurrected workspace")
            start = len(output)
            send(b"\x02")
            wait_for(lambda: b"NORMAL" in output[start:], "leader hint in restored workspace")
            send(b"Tn")
            wait_for(lambda: any(p["tab_position"] == 1 and p["is_focused"] and not p["is_plugin"]
                                 for p in panes(second)), "new shell tab")
            start = len(output)
            send(b"\x02")
            wait_for(lambda: b"NORMAL" in output[start:], "leader hint in new tab")
            print("Real PTY smoke test passed.")
        except Exception:
            for name in cli("list-sessions", "--short").stdout.splitlines():
                print(name, [(p["title"], p["exit_status"]) for p in panes(name)])
            print(repr(bytes(output[-1500:])))
            raise
        finally:
            for session in cli("list-sessions", "--short").stdout.splitlines():
                if session.startswith("ide-"):
                    cli("kill-session", session)
            for fd, proc in clients:
                proc.terminate()
                proc.wait(timeout=5)
                os.close(fd)
            os.close(directory_fd)


if __name__ == "__main__":
    main()
