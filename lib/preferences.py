import shlex
import tomllib

from common import CONFIG, IDEError

APPLICATIONS = {"git": "lazygit", "database": "sqlit", "http": "atac", "files": "yazi",
                "containers": "lazydocker", "codex": "codex"}
CONVENTIONS = ("build", "run", "dev", "test", "check", "format", "lint")


def preferences(root):
    path = CONFIG / "ide.toml"
    try:
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except FileNotFoundError:
        data = {}
    sections = {"editor", "applications", "tasks"}
    if data.keys() - (sections | {"projects"}):
        raise IDEError("Unknown top-level IDE preferences.")
    projects = data.get("projects", {})
    if not isinstance(projects, dict):
        raise IDEError("[projects] must be a table.")
    override = projects.get(str(root), {})
    if not isinstance(override, dict) or override.keys() - sections:
        raise IDEError("Project preferences must be a table.")
    merged = {}
    for section, defaults in (
        ("editor", {"command": "fresh"}),
        ("applications", APPLICATIONS),
        ("tasks", {name: name for name in CONVENTIONS}),
    ):
        merged[section] = values = dict(defaults)
        for layer in (data, override):
            entries = layer.get(section, {})
            if not isinstance(entries, dict) or entries.keys() - defaults.keys():
                raise IDEError(f"Invalid keys or table for [{section}].")
            for name, value in entries.items():
                if not isinstance(value, str) or not value.strip():
                    raise IDEError(f"[{section}].{name} must be a nonempty string.")
                values[name] = value if section == "tasks" else shlex.split(value)
        if section != "tasks":
            for name, value in values.items():
                if isinstance(value, str):
                    values[name] = [value]
                elif not value[0]:
                    raise IDEError(f"[{section}].{name} needs an executable.")
    return merged
