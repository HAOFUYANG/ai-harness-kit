"""Installed standard-pack discovery and workflow/role-aware document selection.

The source repository keeps its packs in ``standards/`` as Markdown only.  At
install time those files are copied to ``.harness/standards/`` as managed
project files.  Workflow/role routing lives in the package-level
``standards_catalog.json`` so the standard document tree stays pure Markdown.
"""
from __future__ import annotations

import json
from pathlib import Path, PurePosixPath
import re

from .storage import HarnessError, read_bytes

STANDARDS_DIR = ".harness/standards"
CUSTOM_STANDARDS_DIR = ".harness/custom/standards"
CUSTOM_STANDARDS_CATALOG = ".harness/custom/standards_catalog.json"
CATALOG_PATH = Path(__file__).with_name("standards_catalog.json")
_PACK_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}")


def load_standard_catalog() -> dict:
    try:
        value = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        raise HarnessError(f"标准包 catalog 不存在或格式无效：{CATALOG_PATH}: {exc}") from exc
    if not isinstance(value, dict) or value.get("schema_version") != 1 or not isinstance(value.get("packs"), dict):
        raise HarnessError(f"标准包 catalog 结构无效：{CATALOG_PATH}")
    return value


def _load_custom_standard_packs(root: Path) -> tuple[dict, list[dict]]:
    """Read the user-owned pack docs catalog; malformed data never crashes context."""
    raw = read_bytes(root, CUSTOM_STANDARDS_CATALOG)
    if raw is None:
        return {}, []
    try:
        value = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        return {}, [{"pack": None, "path": CUSTOM_STANDARDS_CATALOG,
                     "reason": f"自定义标准包 catalog 不是合法 JSON：{exc}"}]
    if not isinstance(value, dict) or value.get("schema_version") != 1 or not isinstance(value.get("packs"), dict):
        return {}, [{"pack": None, "path": CUSTOM_STANDARDS_CATALOG,
                     "reason": "自定义标准包 catalog 必须包含 schema_version: 1 和 packs 对象"}]
    builtin_ids = set(load_standard_catalog().get("packs", {}))
    packs = {}
    issues = []
    for pack_id, meta in value["packs"].items():
        if not isinstance(pack_id, str) or not _PACK_ID_RE.fullmatch(pack_id):
            issues.append({"pack": str(pack_id), "path": CUSTOM_STANDARDS_CATALOG,
                           "reason": "自定义标准包 id 不合法"})
            continue
        if pack_id in builtin_ids:
            issues.append({"pack": pack_id, "path": CUSTOM_STANDARDS_CATALOG,
                           "reason": "自定义标准包不能占用内置标准包 id"})
            continue
        if not isinstance(meta, dict):
            issues.append({"pack": pack_id, "path": CUSTOM_STANDARDS_CATALOG,
                           "reason": "标准包定义必须是对象"})
            continue
        packs[pack_id] = meta
    return packs, issues


def standard_pack_ids(root: Path | None = None) -> list[str]:
    ids = set(load_standard_catalog().get("packs", {}))
    if root is not None:
        custom, _issues = _load_custom_standard_packs(Path(root))
        ids.update(custom)
    return sorted(ids)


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
        result = {"title": str(value.get("title") or path), "when": str(value.get("when") or "")}
        if isinstance(value.get("stack"), dict):
            result["stack"] = value["stack"]
        return result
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


def _stack_tokens(value: str) -> set[str]:
    return {token for token in re.split(r"[^a-z0-9+#]+", value.lower()) if token}


def _project_stack(root: Path) -> dict | None:
    """Describe the project's detected stack from profile.json, if available."""
    raw = read_bytes(root, ".harness/profile.json")
    if raw is None:
        return None
    try:
        profile = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(profile, dict):
        return None
    labels: list[str] = []
    for item in profile.get("languages") or []:
        if isinstance(item, str) and item.strip():
            labels.append(item.strip())
    for stack in profile.get("stacks") or []:
        if isinstance(stack, dict):
            for key in ("id", "name"):
                if isinstance(stack.get(key), str) and stack[key].strip():
                    labels.append(stack[key].strip())
    runtime = profile.get("runtime")
    if isinstance(runtime, dict):
        for key, value in runtime.items():
            if key in {"node", "python", "java", "go", "ruby", "php", "deno", "bun"}:
                labels.append(str(key))
            elif key == "package_manager" and isinstance(value, str) and value.strip():
                labels.append(value.strip())
    if not labels:
        return None
    tokens: set[str] = set()
    for label in labels:
        tokens |= _stack_tokens(label)
    return {"tokens": tokens, "text": " ".join(labels).lower(), "labels": sorted(set(labels))}


def _stack_mismatch(meta: dict, project: dict | None, *, scope: str = "pack") -> dict | None:
    """Return mismatch details when a pack or document declares a stack the project lacks.

    Unknown/empty project profiles never downgrade anything: without positive
    evidence of a different stack the routing stays as authored.
    """
    stack = meta.get("stack") if isinstance(meta, dict) else None
    if not isinstance(stack, dict) or not project:
        return None
    languages = sorted(str(x).strip().lower() for x in stack.get("languages") or []
                       if isinstance(x, str) and x.strip())
    frameworks = [str(x).strip().lower() for x in stack.get("frameworks") or []
                  if isinstance(x, str) and x.strip()]
    if not languages and not frameworks:
        return None
    if languages and project["tokens"] & set(languages):
        return None
    if any(framework in project["text"] for framework in frameworks):
        return None
    target = "标准包" if scope == "pack" else "规范文档"
    return {
        "languages": languages,
        "frameworks": frameworks,
        "project": project["labels"],
        "note": f"项目技术栈与{target}声明不匹配：相关必读文档已降级为 optional_read，"
                "只借鉴检查方法，不照搬实现约束。",
    }


def _doc_entries(root: Path, context_map: dict, base_relative: str, profile: dict,
                 names: tuple[str, ...], pack_id: str,
                 project_stack: dict | None = None) -> tuple[list[dict], list[dict]]:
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
            item = {
                "pack": pack_id,
                "path": path,
                "title": meta["title"],
                "when": meta["when"],
                "exists": data is not None,
                "chars": len(data.decode("utf-8", errors="replace")) if data is not None else 0,
            }
            mismatch = _stack_mismatch(meta, project_stack, scope="document")
            if mismatch:
                item["stack_mismatch"] = mismatch
            target.append(item)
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
    project_stack = _project_stack(root)
    try:
        builtin = load_standard_catalog()["packs"]
    except HarnessError as exc:
        result["missing"].append({"pack": None, "path": CATALOG_PATH.name,
                                  "reason": str(exc)})
        builtin = {}
    custom, custom_issues = _load_custom_standard_packs(root)
    result["missing"].extend(custom_issues)

    seen: dict[str, dict] = {}
    for pack_id in pack_ids:
        if pack_id in builtin:
            meta = builtin[pack_id]
            base_relative = f"{STANDARDS_DIR}/{pack_id}"
            origin = "builtin"
        elif pack_id in custom:
            meta = custom[pack_id]
            base_relative = f"{CUSTOM_STANDARDS_DIR}/{pack_id}"
            origin = "custom"
        else:
            result["missing"].append({"pack": pack_id, "path": CATALOG_PATH.name,
                                      "reason": "未注册的标准包"})
            continue
        if not isinstance(meta, dict):
            result["missing"].append({"pack": pack_id, "path": CUSTOM_STANDARDS_CATALOG,
                                      "reason": "标准包定义必须是对象"})
            continue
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
        mismatch = _stack_mismatch(meta, project_stack)
        pack_record = {
            "id": pack_id,
            "title": str(meta.get("title") or pack_id),
            "origin": origin,
            "entry": pack_entry,
            "scope_note": str(meta.get("scope_note") or ""),
        }
        if mismatch:
            pack_record["stack_mismatch"] = mismatch
        result["packs"].append(pack_record)

        for section, key in (("workflows", workflow_id), ("roles", role)):
            if not key:
                continue
            profiles = meta.get(section)
            if not isinstance(profiles, dict):
                continue
            must, optional = _doc_entries(root, meta, base_relative,
                                          profiles.get(key) or {}, ("must_read", "optional"),
                                          pack_id, project_stack=project_stack)
            effective_must = []
            for item in must:
                if mismatch or item.get("stack_mismatch"):
                    optional.append(dict(item, downgraded=True))
                else:
                    effective_must.append(item)
            for item in effective_must:
                current = seen.setdefault(item["path"], dict(item, required=True))
                current["required"] = True
            for item in optional:
                if item["path"] not in seen:
                    seen[item["path"]] = dict(item, required=False)
                elif item.get("downgraded"):
                    seen[item["path"]]["downgraded"] = True

    for path, item in seen.items():
        (result["must_read"] if item.pop("required") else result["optional_read"]).append(item)
    for item in result["must_read"] + result["optional_read"]:
        if not item["exists"]:
            result["missing"].append({"pack": item["pack"], "path": item["path"],
                                      "reason": "标准文档不存在"})
    return result
