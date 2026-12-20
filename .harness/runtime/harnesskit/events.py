"""Append-only cross-task event ledger.

The existing per-task run artifacts remain the source of detailed evidence.
This ledger only records small, privacy-safe metadata about what happened.
"""
from __future__ import annotations

import json
from pathlib import Path

from .storage import now, safe

EVENTS_PATH = ".harness/logs/events.jsonl"


def append_event(root: Path, event: str, **fields) -> bool:
    """Append one event line.  Never let audit logging break the main action."""
    try:
        path = safe(root, EVENTS_PATH)
    except Exception:
        return False
    if not (root / ".harness").is_dir():
        return False
    payload = {"at": now(), "event": event}
    payload.update(fields)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")
        return True
    except OSError:
        return False


def read_events(root: Path, *, limit: int = 50) -> list[dict]:
    """Return the last ``limit`` valid event records (for read-only tools)."""
    try:
        path = safe(root, EVENTS_PATH)
        if not path.is_file():
            return []
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return []
    result: list[dict] = []
    for line in lines[-limit:]:
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if isinstance(value, dict):
            result.append(value)
    return result
