from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
from pathlib import Path
import re

from common import IDEError, STATE, atomic_write, read_json

REGISTRY = STATE / "projects.json"


@contextmanager
def lock(name):
    STATE.mkdir(parents=True, exist_ok=True)
    with (STATE / name).open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def projects():
    return read_json(REGISTRY, {})


def store(entries):
    atomic_write(REGISTRY, json.dumps(entries, indent=2) + "\n")


def project_path(raw):
    return Path(raw).expanduser().resolve()


def register(path):
    label = path.name or "root"
    slug = re.sub(r"[^A-Za-z0-9_-]+", "-", label).strip("-")[:28] or "project"
    digest = hashlib.sha256(bytes(path)).hexdigest()[:24]
    with lock("projects.lock"):
        entries = projects()
        project = entries.setdefault(str(path), {
            "name": label, "path": str(path), "workspace": f"ide-{slug}-{digest}",
        })
        project["last_opened"] = datetime.now(timezone.utc).isoformat()
        store(entries)
    return project


def update(identifier, name=None):
    with lock("projects.lock"):
        entries = projects()
        path = str(project_path(identifier))
        if path not in entries:
            matches = [key for key, project in entries.items()
                       if identifier in (project["name"], project["workspace"])]
            if len(matches) != 1:
                candidates = ", ".join(matches)
                raise IDEError(f"Ambiguous project. Use a path: {candidates}" if matches
                               else f"Unknown project: {identifier}")
            path = matches[0]
        if name is None:
            del entries[path]
        else:
            if not name.strip():
                raise IDEError("A project name cannot be empty.")
            entries[path]["name"] = name
        store(entries)
