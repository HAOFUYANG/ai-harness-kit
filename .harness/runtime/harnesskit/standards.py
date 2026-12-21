"""Installed standard-pack discovery and workflow/role-aware document selection.

The source repository keeps its packs in ``standards/``.  At install time those
files are copied to ``.harness/standards/`` as managed project files.  The
machine-readable registry points at per-pack context maps; task context uses
those maps to select only the standard documents relevant to the workflow and
current role.
"""
from __future__ import annotations

import json
from pathlib import Path, PurePosixPath

from .storage import read_bytes

STANDARDS_DIR = ".harness/standards"


def builtin_standard_files() -> dict[str, str]:
    """Return the source checkout's standard pack files in install-relative form."""
    source = Path(__file__).resolve().parent.parent / "standards"
    if not source.is_dir():
        return {}
    files: dict[str, str] = {}
    for path in sorted(source.rglob("*")):
        if not path.is_file() or path.name == ".DS_Store":
            continue
        relative = path.relative_to(source).as_posix()
        files[f"{STANDARDS_DIR}/{relative}"] = path.read_text(encoding="utf-8")
    return files


def _doc_meta(context_map: dict, path: str) -> dict:
    known = context_map.get("documents") or {}
    value = known.get(path) if isinstance(known, dict) else None
    if isinstance(value, dict):
        return {"title": str(value.get("title") or path), "when": str(value.get("when") or "")}
    if isinstance(value, str):
        return {"title": value, "when": ""}
    return {"title": path, "when": ""}


def _safe_relative(value) -> str | None:
    if not isinstance(value, str) or not value.strip() or "\\" in value:
        return None
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or "." in path.parts:
        return None
    return path.as_posix()


def _doc_entries(root: Path, context_map: dict, base_relative: str, profile: dict,
                 names: tuple[str, ...]) -> tuple[list[dict], list[dict]]:
    must, optional = [], []
    for name, target in zip(names, (must, optional)):
        values = profile.get(name) if isinstance(profile, dict) else None
        if not isinstance(values, list):
            continue
        for value in values:
            if isinstance(value, dict):
                value = value.get("path")
            relative = _safe_relative(value)
            if relative is None:
                continue
            path = f"{base_relative}/{relative}"
            data = read_bytes(root, path)
            meta = _doc_meta(context_map, relative)
            target.append({
                "path": path,
                "title": meta["title"],
                "when": meta["when"],
                "exists": data is not None,
                "chars": len(data.decode("utf-8", errors="replace")) if data is not None else 0,
            })
    return must, optional


def standard_context(root: Path, pack_ids: list[str], workflow_id: str,
                     role: str | None = None) -> dict:
    """Resolve standard documents selected for a task's workflow and role.

    Missing registries, packs or files are reported in ``missing`` instead of
    crashing context generation: standards are navigation aids and must never
    make task state unreadable.  Unknown pack ids are explicit in the result.
    """
    result = {"packs": [], "must_read": [], "optional_read": [], "missing": []}
    if not pack_ids:
        return result

    root = Path(root)
    registry_path = f"{STANDARDS_DIR}/index.json"
    raw = read_bytes(root, registry_path)
    registry = None
    if raw is not None:
        try:
            registry = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            registry = None
    if not isinstance(registry, dict) or not isinstance(registry.get("packs"), dict):
        result["missing"].append({"pack": None, "path": registry_path,
                                  "reason": "标准包注册表不存在或格式无效"})
        return result

    seen: dict[str, dict] = {}
    for pack_id in pack_ids:
        meta = registry["packs"].get(pack_id)
        if not isinstance(meta, dict):
            result["missing"].append({"pack": pack_id, "path": registry_path,
                                      "reason": "未注册的标准包"})
            continue
        map_rel = _safe_relative(meta.get("context_map") or f"{pack_id}/context-map.json")
        if map_rel is None:
            result["missing"].append({"pack": pack_id, "path": registry_path,
                                      "reason": "context_map 路径无效"})
            continue
        map_path = f"{STANDARDS_DIR}/{map_rel}"
        map_raw = read_bytes(root, map_path)
        context_map = None
        if map_raw is not None:
            try:
                context_map = json.loads(map_raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                context_map = None
        if not isinstance(context_map, dict) or context_map.get("schema_version") != 1:
            result["missing"].append({"pack": pack_id, "path": map_path,
                                      "reason": "context-map.json 不存在或格式无效"})
            continue

        base_relative = f"{STANDARDS_DIR}/{PurePosixPath(map_rel).parent.as_posix()}"
        pack_entry = None
        entry_rel = _safe_relative(context_map.get("entry"))
        if entry_rel:
            entry_path = f"{base_relative}/{entry_rel}"
            entry_data = read_bytes(root, entry_path)
            pack_entry = {
                "path": entry_path,
                "exists": entry_data is not None,
                "chars": len(entry_data.decode("utf-8", errors="replace")) if entry_data is not None else 0,
            }
        result["packs"].append({
            "id": pack_id,
            "title": str(context_map.get("title") or meta.get("title") or pack_id),
            "entry": pack_entry,
            "scope_note": str(context_map.get("scope_note") or ""),
        })

        for section, key in (("workflows", workflow_id), ("roles", role)):
            if not key:
                continue
            profiles = context_map.get(section)
            if not isinstance(profiles, dict):
                continue
            must, optional = _doc_entries(root, context_map, base_relative,
                                           profiles.get(key) or {}, ("must_read", "optional"))
            for item in must:
                current = seen.setdefault(item["path"], dict(item, required=True))
                current["required"] = True
            for item in optional:
                if item["path"] not in seen:
                    seen[item["path"]] = dict(item, required=False)

    for path, item in seen.items():
        (result["must_read"] if item.pop("required") else result["optional_read"]).append(item)
    return result
