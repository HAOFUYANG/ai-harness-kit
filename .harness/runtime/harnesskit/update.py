"""Safe source-driven self-update for an installed harness.

The command is intentionally a thin orchestrator around the new source's
``harness.py upgrade`` command: installation logic and conflicts stay in one
place.  It adds source resolution, a preflight dry-run, protected-data
verification and a persistent update record.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from . import __version__
from .storage import HarnessError, atomic, encoded, manifest, now, read_json

UPDATE_CONFIG = ".harness/update.json"
_PROJECT_MANUAL_HEADING = "## 人工补充区（自动分析不覆盖）"


def _default_config() -> dict:
    return {"schema_version": 1, "source": None, "last_update": None}


def load_update_config(root: Path) -> dict:
    path = root / UPDATE_CONFIG
    if not path.exists():
        return _default_config()
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError) as exc:
        raise HarnessError(f"无效 update 配置：{UPDATE_CONFIG}: {exc}") from exc
    if not isinstance(value, dict) or value.get("schema_version") != 1:
        raise HarnessError("不支持的 update 配置 schema")
    value.setdefault("source", None)
    value.setdefault("last_update", None)
    return value


def save_update_config(root: Path, config: dict) -> None:
    atomic(root, UPDATE_CONFIG, encoded(config))


def _protected_paths(root: Path) -> list[str]:
    """Source-of-truth project data that an update must never change.

    Excluded derived files: tasks/index.json, progress.auto.json and runs/*
    (logs may be sanitized/archived); memory READMEs are documentation, not
    project memory entries.
    """
    result: list[str] = []

    def walk(base: Path, skip_readme: bool = False):
        if not base.is_dir():
            return
        for parent, dirs, files in os.walk(base, followlinks=False):
            dirs[:] = sorted(d for d in dirs if not (Path(parent) / d).is_symlink())
            for name in sorted(files):
                path = Path(parent) / name
                if path.is_symlink():
                    continue
                if skip_readme and name.upper() == "README.MD":
                    continue
                result.append(path.relative_to(root).as_posix())

    tasks = root / ".harness/tasks"
    if tasks.is_dir():
        for parent, dirs, files in os.walk(tasks, followlinks=False):
            relative_parts = Path(parent).relative_to(tasks).parts
            # The source of truth.  Runs are execution evidence managed by
            # log rotation; they are not task state.
            dirs[:] = sorted(d for d in dirs if d != "runs")
            for name in sorted(files):
                path = Path(parent) / name
                if path.is_symlink():
                    continue
                if not relative_parts and name == "index.json":
                    continue
                if name == "progress.auto.json":
                    continue
                result.append(path.relative_to(root).as_posix())

    walk(root / ".harness/memory", skip_readme=True)
    notes = root / ".harness/analysis/notes.md"
    if notes.is_file() and not notes.is_symlink():
        result.append(notes.relative_to(root).as_posix())
    events = root / ".harness/logs/events.jsonl"
    if events.is_file() and not events.is_symlink():
        result.append(events.relative_to(root).as_posix())

    # The auto-generated header of project.md may refresh; only its human appendix
    # is protected here (stored as a synthetic path).
    project_md = root / ".harness/project.md"
    if project_md.is_file() and not project_md.is_symlink():
        text = project_md.read_text(encoding="utf-8", errors="replace")
        manual = text.split(_PROJECT_MANUAL_HEADING, 1)[1] if _PROJECT_MANUAL_HEADING in text else text
        result.append("__.project_manual__")
        result.sort()

    return sorted(set(result))


def protected_snapshot(root: Path) -> dict:
    """A stable digest over task state, memory entries and human notes."""
    files = _protected_paths(root)
    hasher = hashlib.sha256()
    count = 0
    project_manual = None
    project_md = root / ".harness/project.md"
    if project_md.is_file() and not project_md.is_symlink():
        text = project_md.read_text(encoding="utf-8", errors="replace")
        project_manual = text.split(_PROJECT_MANUAL_HEADING, 1)[1] if _PROJECT_MANUAL_HEADING in text else text
    for name in files:
        if name == "__.project_manual__":
            data = (project_manual or "").encode("utf-8")
        else:
            try:
                data = (root / name).read_bytes()
            except OSError:
                continue
        hasher.update(name.encode("utf-8") + b"\0")
        hasher.update(hashlib.sha256(data).digest())
        count += 1
    return {"sha256": hasher.hexdigest(), "files": count}


def _source_from_value(root: Path, value: str | None, *, base: Path | None = None) -> Path | None:
    if not value:
        return None
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = (base or Path.cwd()) / path
    path = path.resolve()
    if path.is_file() and path.name == "harness.py":
        path = path.parent
    if not (path / "harness.py").is_file():
        raise HarnessError(f"更新源不是 harness source checkout：{path}（找不到 harness.py）")
    return path


def resolve_update_source(root: Path, explicit: str | None = None) -> Path:
    if explicit:
        source = _source_from_value(root, explicit, base=Path.cwd())
        if source:
            return source
    env_value = os.environ.get("HARNESS_UPDATE_SOURCE")
    if env_value:
        source = _source_from_value(root, env_value, base=Path.cwd())
        if source:
            return source
    config = load_update_config(root)
    source = _source_from_value(root, config.get("source"), base=root)
    if source:
        return source
    raise HarnessError(
        "没有更新源。传 `--source /path/to/ai-harness-kit`，"
        "或设置 HARNESS_UPDATE_SOURCE，或在 .harness/update.json 写 source"
    )


def _run_source_upgrade(source: Path, root: Path, *, dry_run: bool) -> dict:
    command = [sys.executable, str(source / "harness.py"), "--project", str(root), "upgrade"]
    if dry_run:
        command.append("--dry-run")
    proc = subprocess.run(command, cwd=str(root), capture_output=True, text=True)
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        raise HarnessError(f"源 harness upgrade 失败（exit {proc.returncode}）：{detail[:2000]}")
    try:
        output = json.loads(proc.stdout)
    except ValueError as exc:
        raise HarnessError("源 harness.py 没有输出可解析的 upgrade JSON") from exc
    return output


def update_harness(root: Path, source: str | None = None, *, dry_run: bool = False) -> dict:
    """Preflight then apply a harness update from a newer source checkout."""
    root = Path(root).resolve()
    current = manifest(root)
    source_path = resolve_update_source(root, source)
    preflight = _run_source_upgrade(source_path, root, dry_run=True)
    result = {
        "ok": True, "dry_run": dry_run, "source": str(source_path),
        "from_version": current["kit_version"], "to_version": preflight.get("kit_version"),
        "changed": preflight.get("changed", []), "removed": preflight.get("removed", []),
        "conflicts_replaced": preflight.get("conflicts_replaced", []),
        "core_files_restored": preflight.get("core_files_restored", []),
        "customization": preflight.get("customization", {}),
        "protected_unchanged": None,
    }
    if dry_run:
        return result

    before = protected_snapshot(root)
    applied = _run_source_upgrade(source_path, root, dry_run=False)
    after = protected_snapshot(root)
    unchanged = before["sha256"] == after["sha256"]
    result.update({
        "ok": unchanged, "protected_unchanged": unchanged,
        "to_version": applied.get("kit_version"),
        "changed": applied.get("changed", []), "removed": applied.get("removed", []),
        "conflicts_replaced": applied.get("conflicts_replaced", []),
        "core_files_restored": applied.get("core_files_restored", []),
        "customization": applied.get("customization", {}),
        "backup_id": applied.get("backup_id"),
        "protected": {"files": after["files"], "sha256": after["sha256"]},
    })
    if not unchanged:
        result["error"] = "受保护任务/记忆在升级后发生变化；请检查 backup_id 对应备份并人工恢复"
        result["rollback_hint"] = (
            f"python3 .harness/run.py restore {applied.get('backup_id')}"
            if applied.get("backup_id") else None
        )
        return result

    config = load_update_config(root)
    config["source"] = str(source_path)
    config["last_update"] = {
        "at": now(), "from_version": current["kit_version"],
        "to_version": applied.get("kit_version"),
        "backup_id": applied.get("backup_id"),
        "source": str(source_path),
    }
    save_update_config(root, config)
    result["update_config"] = UPDATE_CONFIG
    return result
