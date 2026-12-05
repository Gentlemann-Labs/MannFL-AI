"""Local storage for user-selected reference snapshots."""
import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

_lock = Lock()


def _path():
    root = Path(os.environ.get("LOCALAPPDATA", Path.home()))
    return root / "MannFLAI" / "references.json"


def _read():
    try:
        value = json.loads(_path().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    if not isinstance(value, list):
        raise ValueError("Invalid reference library")
    return value


def list_references():
    with _lock:
        return _read()


def get_reference(reference_id):
    with _lock:
        return next((item for item in _read() if item.get("id") == reference_id), None)


def save_reference(name, snapshot):
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 80:
        raise ValueError("Reference name must contain 1–80 characters")
    if not isinstance(snapshot, dict):
        raise ValueError("Invalid snapshot")
    entry = {"id": uuid.uuid4().hex, "name": name.strip(),
             "captured_at": datetime.now(timezone.utc).isoformat(), "snapshot": snapshot}
    with _lock:
        path = _path()
        existing = _read()
        if len(existing) >= 100:
            raise ValueError("Reference library is full (100 entries)")
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(existing + [entry], ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temporary, path)
    return entry
