"""Durable, evidence-bearing memory for ai-harness-kit.

Memory is not task state and not an analysis fact.  It is a small curated set of
project decisions / lessons which can be retrieved when relevant.  New entries
start as candidate until a person (or the lead agent) approves them.
"""
from __future__ import annotations

import json
from pathlib import Path
import re

from .events import append_event
from .storage import HarnessError, atomic, encoded, now, read_bytes, read_json

INDEX_PATH = ".harness/memory/index.json"
MEMORY_README = ".harness/memory/README.md"
TYPE_INFO = {
    "lesson": {"prefix": "L", "dir": "lessons"},
    "decision": {"prefix": "ADR", "dir": "decisions"},
}
_VALID_STATUS = {"candidate", "active", "stale", "superseded", "rejected"}
_VALID_CONFIDENCE = {"verified", "inferred", "unknown"}


def _default_index() -> dict:
    return {"schema_version": 1, "entries": []}


def load_memory_index(root: Path) -> dict:
    path = root / INDEX_PATH
    if not path.exists():
        return _default_index()
    data = read_json(root, INDEX_PATH)
    if not isinstance(data, dict) or data.get("schema_version") != 1 or not isinstance(data.get("entries"), list):
        raise HarnessError("memory/index.json 结构无效")
    for entry in data["entries"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("id"), str):
            raise HarnessError("memory/index.json 存在无效条目")
    return data


def _save_index(root: Path, data: dict) -> None:
    atomic(root, INDEX_PATH, encoded(data))


def _validate_strings(value, label):
    if value is None:
        return []
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list) or any(not isinstance(item, str) or not item.strip() for item in value):
        raise HarnessError(f"{label} 必须是非空字符串或字符串数组")
    return [item.strip() for item in value]


def _next_id(index: dict, memory_type: str) -> str:
    prefix = TYPE_INFO[memory_type]["prefix"]
    number = 0
    for entry in index["entries"]:
        match = re.fullmatch(re.escape(prefix) + r"-(\d+)", str(entry.get("id", "")))
        if match:
            number = max(number, int(match.group(1)))
    return f"{prefix}-{number + 1:04d}"


def _body_path(memory_type: str, memory_id: str) -> str:
    return f".harness/memory/{TYPE_INFO[memory_type]['dir']}/{memory_id}.md"


def _entry_by_id(index: dict, memory_id: str) -> dict:
    for entry in index["entries"]:
        if entry.get("id") == memory_id:
            return entry
    raise HarnessError(f"不存在的 memory：{memory_id}")


def _read_body(root: Path, entry: dict) -> str:
    data = read_bytes(root, entry.get("path", ""))
    return data.decode("utf-8", errors="replace") if data is not None else ""


def add_memory(root: Path, memory_type: str, title: str, body: str, *,
               tags=None, paths=None, source_task: str | None = None,
               confidence: str = "inferred", status: str = "candidate",
               updated_by: str | None = None) -> dict:
    if memory_type not in TYPE_INFO:
        raise HarnessError("memory type 只能是 lesson 或 decision")
    if not str(title).strip() or not str(body).strip():
        raise HarnessError("memory title 和 body 不能为空")
    if confidence not in _VALID_CONFIDENCE:
        raise HarnessError("memory confidence 必须是 verified / inferred / unknown")
    if status not in {"candidate", "active"}:
        raise HarnessError("memory add status 只能是 candidate 或 active")
    index = load_memory_index(root)
    memory_id = _next_id(index, memory_type)
    path = _body_path(memory_type, memory_id)
    created = now()
    entry = {
        "id": memory_id,
        "type": memory_type,
        "title": str(title).strip(),
        "path": path,
        "status": status,
        "tags": _validate_strings(tags, "tags"),
        "paths": _validate_strings(paths, "paths"),
        "source_task": source_task or None,
        "created_at": created,
        "updated_at": created,
        "last_verified": created if confidence == "verified" else None,
        "superseded_by": None,
        "confidence": confidence,
    }
    if updated_by:
        entry["updated_by"] = updated_by
    content = (
        f"# {entry['title']}\n\n"
        f"- id: `{memory_id}`\n"
        f"- type: `{memory_type}`\n"
        f"- tags: {', '.join(entry['tags']) or '—'}\n"
        f"- paths: {', '.join(entry['paths']) or '—'}\n"
        f"- source_task: {source_task or '—'}\n"
        f"- created_at: {created}\n\n"
        "## Context\n\n（为什么要记这条：触发场景、问题背景）\n\n"
        "## 结论 / 决策\n\n" + body.strip() + "\n\n"
        "## 为什么 / 怎么应用\n\n（适用范围、反例）\n\n"
        "## Evidence\n\n（任务 id、文件、命令、日期）\n"
    )
    index["entries"].append(entry)
    _save_index(root, index)
    atomic(root, path, content.encode("utf-8"))
    append_event(root, "memory.added", memory_id=memory_id, memory_type=memory_type,
                 status=status)
    return entry


def list_memory(root: Path, *, status: str | None = None, memory_type: str | None = None,
                tag: str | None = None) -> list[dict]:
    index = load_memory_index(root)
    result = []
    for entry in index["entries"]:
        if status and entry.get("status") != status:
            continue
        if memory_type and entry.get("type") != memory_type:
            continue
        if tag and tag not in (entry.get("tags") or []):
            continue
        result.append(entry)
    return result


def get_memory(root: Path, memory_id: str) -> dict:
    index = load_memory_index(root)
    entry = _entry_by_id(index, memory_id)
    return {"entry": entry, "body": _read_body(root, entry)}


def _approve(root: Path, memory_id: str) -> dict:
    index = load_memory_index(root)
    entry = _entry_by_id(index, memory_id)
    if entry.get("status") == "superseded":
        raise HarnessError("已被 superseded 的 memory 不能 approve；请重新创建")
    entry["status"] = "active"
    entry["updated_at"] = now()
    entry["last_verified"] = now()
    _save_index(root, index)
    append_event(root, "memory.approved", memory_id=memory_id)
    return entry


def approve_memory(root: Path, memory_id: str) -> dict:
    return _approve(root, memory_id)


def supersede_memory(root: Path, old_id: str, new_id: str) -> dict:
    if old_id == new_id:
        raise HarnessError("old_id 和 new_id 不能相同")
    index = load_memory_index(root)
    old = _entry_by_id(index, old_id)
    _entry_by_id(index, new_id)
    old["status"] = "superseded"
    old["superseded_by"] = new_id
    old["updated_at"] = now()
    _save_index(root, index)
    append_event(root, "memory.superseded", memory_id=old_id, superseded_by=new_id)
    return old


def stale_memory(root: Path, memory_id: str) -> dict:
    index = load_memory_index(root)
    entry = _entry_by_id(index, memory_id)
    if entry.get("status") == "superseded":
        return entry
    entry["status"] = "stale"
    entry["updated_at"] = now()
    _save_index(root, index)
    append_event(root, "memory.stale", memory_id=memory_id)
    return entry


def search_memory(root: Path, query: str, *, limit: int = 5,
                  status: str = "active") -> list[dict]:
    """Small keyword search over active memory (stdlib only).

    Designers can later swap this for embeddings/repo-wiki search; the CLI
    contract stays the same.
    """
    query = (query or "").strip().lower()
    if not query:
        raise HarnessError("search query 不能为空")
    if limit < 1 or limit > 50:
        raise HarnessError("search limit 必须是 1–50")
    index = load_memory_index(root)
    terms = [item for item in re.split(r"\s+", query) if item]
    matches = []
    for entry in index["entries"]:
        if status != "all" and entry.get("status") != status:
            continue
        body = _read_body(root, entry).lower()
        haystack = "\n".join([
            str(entry.get("title", "")), str(entry.get("type", "")),
            " ".join(entry.get("tags") or []), " ".join(entry.get("paths") or []), body,
        ]).lower()
        score = sum(haystack.count(term) for term in terms)
        # Require every term for multi-word queries; one term is enough for a one-word query.
        if all(term in haystack for term in terms) and score:
            excerpt = ""
            lower = body
            pos = min((lower.find(term) for term in terms if term in lower), default=-1)
            if pos >= 0:
                excerpt = body[max(0, pos - 80):pos + 240].replace("\n", " ").strip()
            matches.append((score, entry, excerpt))
    matches.sort(key=lambda item: (-item[0], item[1].get("id", "")))
    return [
        {"id": entry["id"], "type": entry.get("type"), "title": entry.get("title"),
         "status": entry.get("status"), "tags": entry.get("tags", []),
         "paths": entry.get("paths", []), "source_task": entry.get("source_task"),
         "path": entry.get("path"), "excerpt": excerpt}
        for _, entry, excerpt in matches[:limit]
    ]
