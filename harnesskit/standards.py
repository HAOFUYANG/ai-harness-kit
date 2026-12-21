"""Installed standard-pack discovery and workflow/role-aware document selection.

The source repository keeps its packs in ``standards/`` as Markdown only.  At
install time those files are copied to ``.harness/standards/`` as managed
project files.  Workflow/role routing lives in the package-level
``standards_catalog.json`` so the standard document tree stays pure Markdown.
"""
from __future__ import annotations

import json
from pathlib import Path, PurePosixPath

from .storage import HarnessError, read_bytes

STANDARDS_DIR = ".harness/standards"
CATALOG_PATH = Path(__file__).with_name("standards_catalog.json")


def load_standard_catalog() -> dict:
    try:
        value = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        raise HarnessError(f"标准包 catalog 不存在或格式无效：{CATALOG_PATH}: {exc}") from exc
    if not isinstance(value, dict) or value.get("schema_version") != 1 or not isinstance(value.get("packs"), dict):
        raise HarnessError(f"标准包 catalog 结构无效：{CATALOG_PATH}")
    return value


def standard_pack_ids() -> list[str]:
    return sorted(load_standard_catalog().get("packs", {}))


def builtin_standard_files() -> dict[str, str]:
    """Return the source checkout's Markdown-only standard pack files."""
    source = Path(__file__).resolve().parent.parent / "standards"
    if not source.is_dir():
        return {}
    files: dict[str, str] = {}
    for path in sorted(source.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(source).as_posix()
        if path.suffix.lower() != ".md":
            raise HarnessError(f"标准包目录只允许 Markdown 文件：{relative}")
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

    Missing packs or files are reported in ``missing`` instead of crashing
    context generation: standards are navigation aids and must never make
    task state unreadable.
    """
    result = {"packs": [], "must_read": [], "optional_read": [], "missing": []}
    if not pack_ids:
        return result

    root = Path(root)
    try:
        catalog = load_standard_catalog()
    except HarnessError as exc:
        result["missing"].append({"pack": None, "path": CATALOG_PATH.name,
                                  "reason": str(exc)})
        return result

    seen: dict[str, dict] = {}
    for pack_id in pack_ids:
        meta = catalog["packs"].get(pack_id)
        if not isinstance(meta, dict):
            result["missing"].append({"pack": pack_id, "path": CATALOG_PATH.name,
                                      "reason": "未注册的标准包"})
            continue
        base_relative = f"{STANDARDS_DIR}/{pack_id}"
        pack_entry = None
        entry_rel = _safe_relative(meta.get("entry"))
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
            "title": str(meta.get("title") or pack_id),
            "entry": pack_entry,
            "scope_note": str(meta.get("scope_note") or ""),
        })

        for section, key in (("workflows", workflow_id), ("roles", role)):
            if not key:
                continue
            profiles = meta.get(section)
            if not isinstance(profiles, dict):
                continue
            must, optional = _doc_entries(root, meta, base_relative,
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
