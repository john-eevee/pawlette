import json
import os
import shlex

from common import IDEError, call, require
from preferences import preferences
from workspace import inside, pane, project_root


def display(text):
    return "".join(char if char.isprintable() else " " for char in str(text))


PROJECT_COLORS = (
    "bg:#211b2c,bg+:#3d3049,fg:#f4eaf8,fg+:#fff5ff,"
    "prompt:#f6b8d4,pointer:#f6b8d4,hl:#cdb7ff,hl+:#e4cdff,info:#bcaacc"
)


def pick(rows, prompt, *, cwd=None, preview=None, project_picker=False):
    env = dict(os.environ, FZF_DEFAULT_OPTS="", FZF_DEFAULT_OPTS_FILE="")
    options = ["--prompt", prompt, "--delimiter", "\t", "--with-nth", "2..",
               "--layout", "reverse", "--no-sort", "--no-multi"]
    if project_picker and "NO_COLOR" not in env:
        options += [f"--color={PROJECT_COLORS}", "--pointer=♥"]
    if preview:
        options += ["--preview", preview, "--preview-window", "down,45%,wrap"]
    result = call([require("fzf"), *options], input="".join(f"{i}\t{row}\n"
                  for i, row in enumerate(rows)), capture=True, check=False, cwd=cwd, env=env)
    if result.returncode in (1, 130):
        return None
    result.check_returncode()
    return int(result.stdout.split("\t", 1)[0])


def discover(root):
    return json.loads(call([require("mise"), "tasks", "ls", "--json"],
                           cwd=root, capture=True).stdout)


def execute(name, args, root):
    result = call([require("mise"), "run", name, *args], cwd=root, check=False)
    return result.returncode if result.returncode >= 0 else 128 - result.returncode


def dispatch(name, args, mode):
    if inside():
        pane(f"Task: {display(name)}", ["_task", name, *args], mode=mode, hold=True)
        return 0
    return execute(name, args, project_root())


def conventional(name, args, mode):
    root = project_root()
    name = preferences(root)["tasks"].get(name, name)
    available = discover(root)
    if not any(name == task["name"] or name in task.get("aliases", []) for task in available):
        raise IDEError(f"No mise task named {name!r}. Run ide tasks to browse available tasks.")
    return dispatch(name, args, mode)


def tasks(mode, *, wait_if_empty=False):
    root = project_root()
    available = discover(root)
    if not available:
        print("No mise tasks are available in this directory.")
        if wait_if_empty:
            input("Press Enter to close.")
        return 0
    rows = [f"{display(task['name'])}\t{display(task.get('description') or '')}" for task in available]
    # Select by numeric index. fzf quotes substituted fields for the preview shell.
    preview = f"{shlex.quote(require('mise'))} tasks info -- {{2}}"
    selected = pick(rows, "Task > ", cwd=root, preview=preview)
    if selected is None:
        return 0
    try:
        args = shlex.split(input("Task arguments (Enter for none, Ctrl+D to cancel) > "))
    except (EOFError, KeyboardInterrupt):
        return 0
    return dispatch(available[selected]["name"], args, mode)
