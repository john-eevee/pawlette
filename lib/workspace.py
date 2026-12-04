import json
import os
from pathlib import Path

from common import CONFIG, IDEError, LAUNCHER, ROOT, STATE, atomic_write, call, require, tool_path
from projects import lock, projects

LABELS = {"editor": "Editor", "git": "Git", "database": "Database", "http": "HTTP",
          "files": "Files", "containers": "Containers", "codex": "Codex",
          "terminal": "Terminal"}


def inside():
    return os.environ.get("ZELLIJ_SESSION_NAME")


def project_root():
    for project in projects().values():
        if project["workspace"] == inside():
            return Path(project["path"])
    return Path.cwd()


def zellij(*args, **kwargs):
    return call([require("zellij"), *args], **kwargs)


def action(*args, **kwargs):
    # An explicit session also supports Run bindings that execute in the background.
    return zellij("--session", inside(), "action", *args, **kwargs)


def sessions():
    if not tool_path("zellij"):
        return {}
    output = zellij("list-sessions", "--no-formatting", capture=True, check=False)
    result = {}
    for line in output.stdout.splitlines():
        fields = line.split()
        if fields and fields[0].startswith("ide-"):
            result[fields[0]] = "restorable" if "EXITED" in line.upper() else "active"
    return result


def template(name):
    override = CONFIG / "zellij" / name
    source = override if override.is_file() else ROOT / "config/zellij" / name
    return (source.read_text()
            .replace("@IDE@", json.dumps(str(LAUNCHER), ensure_ascii=False))
            .replace("@LAYOUT_DIR@", json.dumps(str(ROOT / "config/zellij"), ensure_ascii=False)))


def open_workspace(project):
    session, root = project["workspace"], project["path"]
    if inside() == session:
        open_app("editor")
        return
    known = sessions()
    config = STATE / "zellij.kdl"
    layout = template("minimal.kdl") + "\n" + template("config.kdl")
    if inside():
        args = ["switch-session", session]
        if session not in known:
            args += ["--cwd", root, "--layout-string", layout]
        action(*args)
        return
    atomic_write(config, template("config.kdl"))
    args = ["--config", str(config)]
    if session not in known:
        args += ["--layout-string", layout, "attach", "--create", session]
    else:
        args += ["attach", session]
    zellij(*args, cwd=root)


def hide_floats():
    result = action("hide-floating-panes", check=False)
    if result.returncode not in (0, 2):
        result.check_returncode()


def pane(title, args, *, mode="float", hold=False):
    root = project_root()
    placement = {"float": ["--floating"], "split": ["--direction", "down"],
                 "background": ["--direction", "down", "--no-focus"]}
    if mode != "float":
        hide_floats()
    options = [] if hold else ["--close-on-exit"]
    zellij("--session", inside(), "run", "--cwd", str(root), "--name", title,
           *placement[mode], *options, "--", str(LAUNCHER), *args, capture=True)


def open_app(name, *, mode="float"):
    if not inside():
        raise IDEError("Open a project workspace first.")
    title = f"IDE {LABELS[name]}"
    with lock(f"{inside().replace('/', '_')}.panes.lock"):
        if name != "terminal":
            panes = json.loads(action("list-panes", "--json", capture=True).stdout)
            for existing in panes:
                if existing["title"] == title and not existing["is_plugin"]:
                    if name == "editor":
                        hide_floats()
                    action("focus-pane-id", f"terminal_{existing['id']}")
                    return
        if mode == "tab":
            layout = (
                'layout { pane name=' + json.dumps(title) +
                ' command=' + json.dumps(str(LAUNCHER)) +
                ' { args "_application" ' + json.dumps(name) + '; close_on_exit true; }; '
                'pane size=1 borderless=true { plugin location="tab-bar"; }; '
                'pane size=1 borderless=true { plugin location="compact-bar"; }; }'
            )
            action("new-tab", "--name", LABELS[name], "--cwd", str(project_root()),
                   "--layout-string", layout, capture=True)
        else:
            pane(title, ["_application", name], mode=mode)
