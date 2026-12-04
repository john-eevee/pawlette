import json
import os
import shlex

from common import IDEError, call, require
from preferences import preferences
from workspace import action, inside, pane, project_root


def display(text):
    return "".join(char if char.isprintable() else " " for char in str(text))


PICKER_COLORS = (
    "bg:#1e1e2e,bg+:#313244,fg:#cdd6f4,fg+:#cdd6f4,"
    "prompt:#f5c2e7,pointer:#f5c2e7,hl:#cba6f7,hl+:#f5c2e7,info:#a6adc8"
)


def pick(rows, prompt, **options):
    selection = select(rows, prompt, **options)
    return None if selection is None else selection[1]


def select(rows, prompt, *, cwd=None, preview=None, pastel=False, runs=False):
    env = dict(os.environ, FZF_DEFAULT_OPTS="", FZF_DEFAULT_OPTS_FILE="")
    visible_fields = "2..-2" if runs else "2.."
    options = ["--prompt", prompt, "--delimiter", "\t", "--with-nth", visible_fields,
               "--layout", "reverse", "--no-sort", "--no-multi"]
    if pastel and "NO_COLOR" not in env:
        options += [f"--color={PICKER_COLORS}", "--pointer=♥"]
    if runs:
        options += ["--expect=ctrl-r",
                    "--header=Enter: Open output   Ctrl+R: Rerun   Esc: Close"]
    if preview:
        window = "right,50%,wrap" if runs else "down,45%,wrap"
        options += ["--preview", preview, "--preview-window", window]
    result = call([require("fzf"), *options], input="".join(f"{i}\t{row}\n"
                  for i, row in enumerate(rows)), capture=True, check=False, cwd=cwd, env=env)
    if result.returncode in (1, 130):
        return None
    result.check_returncode()
    key, row = result.stdout.split("\n", 1) if runs else ("", result.stdout)
    return key, int(row.split("\t", 1)[0])


def discover(root):
    return json.loads(call([require("mise"), "tasks", "ls", "--all", "--json"],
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


def task_runs(*, interactive=False):
    session = inside()
    if not session:
        raise IDEError("Open a project workspace first.")
    panes = json.loads(action("list-panes", "--json", capture=True).stdout)
    runs = []
    for item in panes:
        if item["is_plugin"] or not item["title"].startswith("Task: "):
            continue
        status = item.get("exit_status")
        if status is not None:
            label = "Passed" if status == 0 else f"Failed ({status})"
            rank = 3 if status == 0 else 1
        elif item.get("exited") or item.get("is_held"):
            label, rank = "Paused", 2
        else:
            label, rank = "Running", 0
        runs.append((rank, int(item["id"]), display(item["title"][6:]), label))
    if not runs:
        print("No task panes in this workspace. Press Ctrl+B, then p to run a task.")
        if interactive:
            input("Press Enter to close.")
        return

    runs.sort(key=lambda run: (run[0], -run[1]))
    rows = [f"{title}  ·  {label}\tterminal_{pane_id}" for _, pane_id, title, label in runs]
    preview = (f"{shlex.quote(require('zellij'))} --session {shlex.quote(session)} "
               "action dump-screen --full --pane-id {-1} | tail -n 60")
    selected = select(rows, "✿ Task runs > ", preview=preview, pastel=True, runs=True)
    if selected is None:
        return
    key, index = selected
    rank, pane_id, _, _ = runs[index]
    target = f"terminal_{pane_id}"
    if key == "ctrl-r" and rank == 0:
        print("This task is already running.")
        if interactive:
            input("Press Enter to close.")
        return
    action("focus-pane-id", target)
    if key == "ctrl-r":
        current = json.loads(action("list-panes", "--json", capture=True).stdout)
        if any(item["id"] == pane_id and (item.get("exited") or item.get("is_held"))
               for item in current if not item["is_plugin"]):
            action("send-keys", "--pane-id", target, "Enter")
