"""Task run-log inspection, sharing safety audit, sanitization and retention."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from pathlib import PurePosixPath
import time
import uuid
from datetime import datetime, timezone

from .events import append_event, read_events
from .redact import redact_text
from .storage import HarnessError, apply, atomic, encoded, read_bytes, read_json, safe
from .tasks import identifier, load_task, task_identifier

_LOG_SUFFIXES = {".json", ".md", ".txt"}
_DEFAULT_RETENTION = {
    "enabled": True,
    "keep_latest_runs": 10,
    "archive_after_days": 7,
    "max_runs_per_task": 100,
    "max_total_mb": 200,
    "max_events_mb": 5,
    "archive_dir": ".harness/logs/archive",
}


def normalize_log_extensions(root: Path) -> dict:
    """Rename legacy run logs from ``.log`` to ``.txt`` (idempotent).

    Only unarchived files below ``.harness/tasks`` are considered.  JSON path
    references to those files are rewritten in the same transaction.
    """
    task_root = root / ".harness/tasks"
    if not task_root.is_dir():
        return {"renamed": 0, "files": [], "backup_id": None}
    renames = {}
    for path in sorted(task_root.rglob("*.log")):
        if not path.is_file() or path.is_symlink():
            continue
        target = path.with_name(path.name[:-4] + ".txt")
        if target.exists():
            continue
        old = path.relative_to(root).as_posix()
        new = target.relative_to(root).as_posix()
        renames[old] = new
    if not renames:
        return {"renamed": 0, "files": [], "backup_id": None}

    changes = {}
    for old, new in renames.items():
        data = read_bytes(root, old)
        if data is not None:
            changes[new] = data
            changes[old] = None
    for path in sorted(task_root.rglob("*.json")):
        relative = path.relative_to(root).as_posix()
        data = read_bytes(root, relative)
        if data is None:
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            continue
        updated = text
        for old, new in renames.items():
            updated = updated.replace(old, new)
        if updated != text:
            changes[relative] = updated.encode("utf-8")
    backup_id = apply(root, changes)
    return {"renamed": len(renames), "files": sorted(renames), "backup_id": backup_id}


def _task_ids(root: Path, task_id: str | None = None) -> list[str]:
    if task_id:
        task_identifier(task_id)
        load_task(root, task_id)
        return [task_id]
    folder = root / ".harness/tasks"
    if not folder.is_dir():
        return []
    return sorted(path.parent.relative_to(folder).as_posix()
                  for path in folder.rglob("task.json"))


def _run_dirs(root: Path, task_id: str) -> list[Path]:
    folder = root / ".harness/tasks" / task_id / "runs"
    if not folder.is_dir():
        return []
    return sorted(path for path in folder.iterdir() if path.is_dir())


def _iter_log_files(root: Path, task_id: str | None = None):
    for tid in _task_ids(root, task_id):
        for run_dir in _run_dirs(root, tid):
            for path in sorted(run_dir.iterdir()):
                if path.is_file() and path.suffix.lower() in _LOG_SUFFIXES:
                    yield tid, run_dir.name, path


def retention_settings(root: Path) -> dict:
    """Read optional config.logging.retention with safe, documented defaults."""
    try:
        config_value = read_json(root, ".harness/config.json")
    except (HarnessError, OSError, ValueError):
        config_value = {}
    logging_cfg = config_value.get("logging") if isinstance(config_value, dict) else {}
    retention = logging_cfg.get("retention") if isinstance(logging_cfg, dict) else {}
    if not isinstance(retention, dict):
        retention = {}
    settings = dict(_DEFAULT_RETENTION)
    for key in ("keep_latest_runs", "max_runs_per_task"):
        value = retention.get(key, settings[key])
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise HarnessError(f"logging.retention.{key} 必须是非负整数")
        settings[key] = value
    for key in ("archive_after_days", "max_total_mb", "max_events_mb"):
        value = retention.get(key, settings[key])
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
            raise HarnessError(f"logging.retention.{key} 必须是非负数")
        settings[key] = float(value)
    for key in ("compress_after_days", "keep_days"):
        if key in retention:
            value = retention[key]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
                raise HarnessError(f"logging.retention.{key} 必须是非负数")
    if "enabled" in retention:
        if not isinstance(retention["enabled"], bool):
            raise HarnessError("logging.retention.enabled 必须是布尔值")
        settings["enabled"] = retention["enabled"]
    archive_dir = str(retention.get("archive_dir", settings["archive_dir"]))
    parsed = PurePosixPath(archive_dir)
    if parsed.is_absolute() or ".." in parsed.parts or not archive_dir.startswith(".harness/logs/"):
        raise HarnessError("logging.retention.archive_dir 必须是 .harness/logs/ 下的相对路径")
    settings["archive_dir"] = parsed.as_posix().rstrip("/")
    # v1.0.1 renamed the old compress_after_days/keep_days pair.  Keep those
    # keys as deprecated aliases so existing project configs still work without
    # rewriting them.  New configurations use archive_after_days only.
    if "archive_after_days" in retention:
        settings["archive_after_days"] = float(retention["archive_after_days"])
    else:
        legacy = [float(retention[key]) for key in ("compress_after_days", "keep_days")
                  if key in retention]
        if legacy:
            settings["archive_after_days"] = min(legacy)
    settings["age_threshold_days"] = settings["archive_after_days"]
    settings["max_total_bytes"] = int(settings["max_total_mb"] * 1024 * 1024)
    settings["max_events_bytes"] = int(settings["max_events_mb"] * 1024 * 1024)
    return settings


def _timestamp_of_run(run_dir: Path) -> float:
    check = run_dir / "check.json"
    if check.is_file():
        try:
            value = json.loads(check.read_text(encoding="utf-8")).get("at")
            if isinstance(value, str):
                return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
        except (OSError, ValueError, TypeError):
            pass
    try:
        return max(path.stat().st_mtime for path in run_dir.iterdir() if path.is_file())
    except (OSError, ValueError):
        return run_dir.stat().st_mtime


def _run_bytes(run_dir: Path) -> int:
    total = 0
    try:
        for path in run_dir.iterdir():
            if path.is_file() and path.name != "archived.json":
                total += path.stat().st_size
    except OSError:
        pass
    return total


def _protected_run_ids(task: dict, settings: dict) -> set[str]:
    ids = [str(item) for item in (task.get("runs") or [])]
    keep = int(settings["keep_latest_runs"])
    protected = set(ids[-keep:]) if keep else set()
    if ids:
        protected.add(ids[-1])
    last = task.get("last_check")
    if isinstance(last, dict) and isinstance(last.get("id"), str):
        protected.add(last["id"])
    return protected


def _collect_run_infos(root: Path, settings: dict, task_id: str | None = None) -> list[dict]:
    infos = []
    now_ts = time.time()
    for tid in _task_ids(root, task_id):
        task = load_task(root, tid)
        protected = _protected_run_ids(task, settings)
        base = root / ".harness/tasks" / tid / "runs"
        if not base.is_dir():
            continue
        listed = [str(item) for item in (task.get("runs") or [])]
        dirs = {path.name for path in base.iterdir() if path.is_dir()}
        for rid in listed + sorted(dirs - set(listed)):
            run_dir = base / rid
            if not run_dir.is_dir():
                continue
            archived = (run_dir / "archived.json").is_file()
            infos.append({
                "task_id": tid, "run_id": rid, "path": run_dir,
                "archived": archived, "protected": rid in protected,
                "bytes": _run_bytes(run_dir),
                "age_days": max(0.0, (now_ts - _timestamp_of_run(run_dir)) / 86400),
            })
    return infos


def _select_archive_runs(infos: list[dict], settings: dict) -> list[dict]:
    """Choose old non-protected runs; explicit CLI calls pass no settings.enabled gate."""
    active = [info for info in infos if not info["archived"]]
    selected = {
        (info["task_id"], info["run_id"])
        for info in active
        if not info["protected"] and info["age_days"] >= settings["age_threshold_days"]
    }

    def still_over():
        remaining = [info for info in active
                     if (info["task_id"], info["run_id"]) not in selected]
        counts: dict[str, int] = {}
        for info in remaining:
            counts[info["task_id"]] = counts.get(info["task_id"], 0) + 1
        total = sum(info["bytes"] for info in remaining)
        return (any(count > settings["max_runs_per_task"] for count in counts.values())
                or total > settings["max_total_bytes"])

    while still_over():
        pool = [info for info in active
                if not info["protected"] and (info["task_id"], info["run_id"]) not in selected]
        if not pool:
            break
        pool.sort(key=lambda info: (-info["age_days"], info["task_id"], info["run_id"]))
        chosen = pool[0]
        selected.add((chosen["task_id"], chosen["run_id"]))
    return sorted(
        [info for info in active if (info["task_id"], info["run_id"]) in selected],
        key=lambda info: (-info["age_days"], info["task_id"], info["run_id"]),
    )


def _archive_index_path(settings: dict) -> str:
    return f"{settings['archive_dir']}/index.json"


def _read_archive_index(root: Path, settings: dict) -> dict:
    path = _archive_index_path(settings)
    try:
        value = read_json(root, path)
    except (HarnessError, OSError, ValueError):
        return {"schema_version": 1, "entries": []}
    if not isinstance(value, dict) or not isinstance(value.get("entries"), list):
        return {"schema_version": 1, "entries": []}
    return value


def _append_archive_index(root: Path, settings: dict, entries: list[dict]) -> None:
    if not entries:
        return
    value = _read_archive_index(root, settings)
    value["entries"].extend(entries)
    atomic(root, _archive_index_path(settings), encoded(value))


def _archive_one_run(root: Path, settings: dict, info: dict, dry_run: bool) -> dict | None:
    run_dir = info["path"]
    files = sorted(
        path for path in run_dir.iterdir()
        if path.is_file() and path.name not in {"archived.json", "check.json"}
    )
    if not files:
        return None
    # Plain directory archive: every original log file is kept verbatim as a
    # readable text/JSON file.  Do not generate tar/zip/gzip artifacts.
    archive_rel = f"{settings['archive_dir']}/{info['task_id']}/{info['run_id']}"
    original_bytes = sum(path.stat().st_size for path in files)
    manifest = [
        {"name": path.name, "bytes": path.stat().st_size,
         "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        for path in files
    ]
    checksum = hashlib.sha256(
        json.dumps(manifest, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    if dry_run:
        return {
            "task_id": info["task_id"], "run_id": info["run_id"],
            "archive": archive_rel, "files": [path.name for path in files],
            "original_bytes": original_bytes, "archive_bytes": None,
            "sha256": None, "dry_run": True, "format": "plain-files",
        }

    archived_at = datetime.now(timezone.utc).isoformat()
    for path, meta in zip(files, manifest):
        atomic(root, f"{archive_rel}/{path.name}", path.read_bytes())
    stub = {
        "schema_version": 1, "task_id": info["task_id"], "run_id": info["run_id"],
        "archived_at": archived_at, "archive": archive_rel,
        "sha256": checksum, "files": [path.name for path in files],
        "file_manifest": manifest, "format": "plain-files",
        "original_bytes": original_bytes, "archive_bytes": original_bytes,
        "kept": ["check.json"],
    }
    atomic(root, f".harness/tasks/{info['task_id']}/runs/{info['run_id']}/archived.json",
           encoded(stub))
    for path in files:
        try:
            safe(root, path.relative_to(root).as_posix()).unlink()
        except OSError:
            pass
    return {
        "task_id": info["task_id"], "run_id": info["run_id"],
        "archive": archive_rel, "files": [path.name for path in files],
        "original_bytes": original_bytes, "archive_bytes": original_bytes,
        "sha256": checksum, "dry_run": False, "format": "plain-files",
    }


def _rotate_events(root: Path, settings: dict, dry_run: bool) -> dict:
    path = root / ".harness/logs/events.jsonl"
    if not path.is_file():
        return {"rotated": False, "bytes": 0}
    size = path.stat().st_size
    limit = settings["max_events_bytes"]
    if size == 0 or size <= limit:
        return {"rotated": False, "bytes": size, "limit_bytes": limit}
    data = path.read_bytes()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    # Keep rotated events as ordinary JSONL text (no .gz / .zip files).
    archive_rel = f"{settings['archive_dir']}/events-{stamp}-{uuid.uuid4().hex[:6]}.jsonl"
    result = {"rotated": True, "bytes": size, "limit_bytes": limit,
              "archive": archive_rel, "events_bytes": len(data),
              "sha256": hashlib.sha256(data).hexdigest(), "format": "jsonl"}
    if dry_run:
        return result
    atomic(root, archive_rel, data)
    atomic(root, ".harness/logs/events.jsonl", b"")
    result["archive_bytes"] = (root / archive_rel).stat().st_size
    return result


def archive_logs(root: Path, task_id: str | None = None, run_id: str | None = None,
                 *, dry_run: bool = False, auto: bool = False) -> dict:
    """Archive eligible old runs (and rotate events on a global invocation)."""
    settings = retention_settings(root)
    if auto and not settings["enabled"]:
        return {"dry_run": dry_run, "skipped": "retention disabled",
                "runs": [], "events": {"rotated": False}}
    if run_id is not None and task_id is None:
        raise HarnessError("logs archive --run 需要同时提供 --task")
    infos = _collect_run_infos(root, settings, task_id)
    if run_id is not None:
        matches = [info for info in infos if info["run_id"] == run_id]
        if not matches:
            raise HarnessError(f"找不到 run：{run_id}")
        target = matches[0]
        if target["archived"]:
            selected = []
        elif target["protected"]:
            raise HarnessError("该 run 是 last_check / 最新保留 run，不允许归档")
        else:
            selected = [target]
    else:
        selected = _select_archive_runs(infos, settings)

    archived = []
    for info in selected:
        result = _archive_one_run(root, settings, info, dry_run)
        if result:
            archived.append(result)

    events = {"rotated": False}
    if task_id is None and run_id is None:
        events = _rotate_events(root, settings, dry_run)

    if not dry_run:
        entries = []
        for item in archived:
            if item.get("sha256"):
                entries.append({"type": "run", "task_id": item["task_id"],
                                "run_id": item["run_id"], "archive": item["archive"],
                                "sha256": item["sha256"], "files": item["files"]})
        if events.get("rotated"):
            entries.append({"type": "events", "archive": events["archive"],
                            "sha256": events["sha256"], "bytes": events["events_bytes"]})
        _append_archive_index(root, settings, entries)
        if archived or events.get("rotated"):
            append_event(root, "logs.archived", runs=len(archived),
                         events_rotated=bool(events.get("rotated")))
    return {"dry_run": dry_run, "runs": archived, "events": events,
            "archive_index": _archive_index_path(settings)}


def _scan_text(text: str) -> int:
    """Return number of would-be replacements (not the secrets themselves)."""
    _, count = redact_text(text)
    return count


def audit_logs(root: Path, task_id: str | None = None) -> dict:
    """Find run-log files which still look like they contain secrets."""
    suspicious = []
    scanned = 0
    for tid, run_id, path in _iter_log_files(root, task_id):
        scanned += 1
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        count = _scan_text(text)
        if count:
            relative = path.relative_to(root).as_posix()
            suspicious.append({"path": relative, "task_id": tid, "run_id": run_id, "count": count})
    return {"files_scanned": scanned, "suspicious": suspicious,
            "total": sum(item["count"] for item in suspicious)}


def sanitize_logs(root: Path, task_id: str | None = None, *, dry_run: bool = False) -> dict:
    """Redact all existing run logs/prompts in place (with backup unless dry-run)."""
    changes = {}
    counts = {}
    for tid, run_id, path in _iter_log_files(root, task_id):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        cleaned, count = redact_text(text)
        if count:
            relative = path.relative_to(root).as_posix()
            changes[relative] = cleaned.encode("utf-8")
            counts[relative] = count
    result = {"dry_run": dry_run, "changed": sorted(changes),
              "redactions": sum(counts.values()), "counts": counts, "backup_id": None,
              "irreversible": True}
    if changes and not dry_run:
        # Deliberately no backup: copying an unredacted secret into
        # .harness/backups would defeat the whole point of sanitizing.
        for relative, payload in changes.items():
            atomic(root, relative, payload)
    return result


def summarize_logs(root: Path, task_id: str | None = None) -> dict:
    """Small, friendly overview for `harness logs summary`."""
    tasks = []
    for tid in _task_ids(root, task_id):
        task = load_task(root, tid)
        last = task.get("last_check") if isinstance(task.get("last_check"), dict) else None
        last_summary = None
        if last:
            last_summary = {
                "id": last.get("id"), "at": last.get("at"), "passed": last.get("passed"),
                "source_unchanged": last.get("source_unchanged"),
                "redactions": last.get("redactions", 0),
                "gates": [{"name": g.get("name"), "exit_code": g.get("exit_code"),
                           "timed_out": g.get("timed_out"), "seconds": g.get("seconds")}
                          for g in last.get("gates", []) if isinstance(g, dict)],
            }
        runs = task.get("runs") if isinstance(task.get("runs"), list) else []
        archived_count = 0
        for run_id in runs:
            run_dir = root / ".harness/tasks" / tid / "runs" / str(run_id)
            if (run_dir / "archived.json").is_file():
                archived_count += 1
        tasks.append({
            "id": tid, "title": task.get("title"), "status": task.get("status"),
            "owner": task.get("owner"), "last_progress_at": task.get("last_progress_at"),
            "next_steps": task.get("next_steps") or [],
            "run_count": len(runs), "latest_run": runs[-1] if runs else None,
            "archived_run_count": archived_count,
            "last_check": last_summary,
        })
    event_limit = 10
    events = read_events(root, limit=event_limit)
    if task_id:
        events = [event for event in events if event.get("task_id") == task_id]
    events_path = root / ".harness/logs/events.jsonl"
    event_count = 0
    if events_path.is_file():
        try:
            event_count = sum(1 for line in events_path.read_text(encoding="utf-8", errors="replace").splitlines()
                              if line.strip())
        except OSError:
            pass
    return {"tasks": tasks, "events": {"path": ".harness/logs/events.jsonl",
                                       "count": event_count, "tail": events},
            "audit": audit_logs(root, task_id)}


def show_logs(root: Path, task_id: str, run_id: str | None = None) -> dict:
    """Return one run's metadata plus its check/worker summaries."""
    task = load_task(root, task_id)
    runs = task.get("runs") if isinstance(task.get("runs"), list) else []
    if run_id is None:
        run_id = runs[-1] if runs else None
    if not run_id:
        raise HarnessError("该任务还没有可查看的 run")
    identifier(run_id)
    base = root / ".harness/tasks" / task_id / "runs" / run_id
    if not base.is_dir():
        raise HarnessError(f"找不到 run：{run_id}")
    files = []
    for path in sorted(base.iterdir()):
        if path.is_file():
            files.append({"path": path.relative_to(root).as_posix(), "bytes": path.stat().st_size})
    check = None
    if (base / "check.json").is_file():
        try:
            check = read_json(root, f".harness/tasks/{task_id}/runs/{run_id}/check.json")
        except (HarnessError, OSError, ValueError):
            check = None
    worker = None
    if (base / "worker.json").is_file():
        try:
            worker = read_json(root, f".harness/tasks/{task_id}/runs/{run_id}/worker.json")
        except (HarnessError, OSError, ValueError):
            worker = None
    archived = None
    archived_files = []
    if (base / "archived.json").is_file():
        try:
            archived = read_json(root, f".harness/tasks/{task_id}/runs/{run_id}/archived.json")
            archived_files = archived.get("files", []) if isinstance(archived, dict) else []
        except (HarnessError, OSError, ValueError):
            archived = None
    events = [event for event in read_events(root, limit=1000) if event.get("run_id") == run_id]
    return {"task_id": task_id, "run_id": run_id, "check": check,
            "worker": worker, "files": files, "archived": archived,
            "archived_files": archived_files, "events": events[-20:]}
