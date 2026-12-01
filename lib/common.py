import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / "bin/ide"


def pawlette_directory(variable, fallback):
    return Path(os.environ.get(variable) or Path.home() / fallback) / "pawlette"


CONFIG = pawlette_directory("XDG_CONFIG_HOME", ".config")
STATE = pawlette_directory("XDG_STATE_HOME", ".local/state")
MANIFEST = STATE / "tools.json"


class IDEError(Exception):
    pass


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as handle:
        try:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
            os.replace(handle.name, path)
        finally:
            Path(handle.name).unlink(missing_ok=True)


def read_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def tool_path(name):
    installed = read_json(MANIFEST, {}).get(name)
    if installed and os.access(installed, os.X_OK):
        return installed
    return shutil.which(name)


def tool_environment():
    env = dict(os.environ)
    locations = read_json(MANIFEST, {})
    directories = dict.fromkeys(str(Path(path).parent) for name, path in locations.items()
                                if name != "mise" and os.access(path, os.X_OK))
    env["PATH"] = os.pathsep.join([*directories, env.get("PATH", "")])
    return env


def require(name):
    path = tool_path(name)
    if not path:
        raise IDEError(f"Missing {name}. Run mise run setup or install it on PATH.")
    return path


def call(command, *, capture=False, check=True, **kwargs):
    return subprocess.run(command, text=True, check=check,
                          stdout=subprocess.PIPE if capture else None, **kwargs)
