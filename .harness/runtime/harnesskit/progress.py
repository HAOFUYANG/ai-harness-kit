"""Derived, auto-updating task progress (not a second source of task state)."""
from __future__ import annotations

from pathlib import Path

from .storage import atomic, encoded, read_bytes
from .tasks import evidence_fingerprint, task_path

AUTO_PROGRESS_NAME = "progress.auto.json"


def _gate_summary(report: dict) -> list[dict]:
    gates = report.get("gates")
    if not isinstance(gates, list):
        return []
    return [
        {"name": gate.get("name"), "exit_code": gate.get("exit_code"),
         "timed_out": gate.get("timed_out"), "seconds": gate.get("seconds")}
        for gate in gates if isinstance(gate, dict)
    ]


def build_task_progress(root: Path, task: dict) -> dict:
    """Return a deterministic projection of current task state/evidence.

    This is for reading and handoff. It never changes task status or validation
    evidence; ``task.json`` remains the source of truth.
    """
    task_id = task["id"]
    report = task.get("last_check") if isinstance(task.get("last_check"), dict) else None
    last_fingerprint = report.get("fingerprint") if report else None
    check_current = False
    if report:
        try:
            check_current = evidence_fingerprint(root, task) == last_fingerprint
        except (OSError, ValueError, KeyError):
            check_current = False

    subtasks = task.get("subtasks") if isinstance(task.get("subtasks"), dict) else {}
    uncollected = []
    for child_id in sorted(subtasks):
        child = subtasks[child_id]
        if not isinstance(child, dict):
            continue
        if child.get("status") != "collected":
            uncollected.append({
                "id": child_id, "role": child.get("role"), "title": child.get("title"),
                "status": child.get("status"),
            })

    acceptance = list(task.get("acceptance") or [])
    blockers = list(task.get("blockers") or [])
    next_steps = list(task.get("next_steps") or [])
    runs = list(task.get("runs") or [])
    status = task.get("status")
    workflow = {}
    try:
        from .definitions import load_catalog
        workflow = load_catalog(root)["workflows"].get((task.get("workflow") or {}).get("id"), {})
    except (OSError, ValueError, KeyError, TypeError):
        workflow = {}
    policy = workflow.get("context_policy") or {}
    recorded_evidence = task.get("evidence") if isinstance(task.get("evidence"), dict) else {}
    pending_evidence = [key for key in (policy.get("required_evidence") or [])
                        if key not in recorded_evidence]
    review_required = bool((workflow.get("subagent_policy") or {}).get("review_required"))
    review_satisfied = (not review_required) or any(
        isinstance(child, dict) and child.get("review_required") and child.get("review_hash")
        for child in subtasks.values()
    )

    if status == "done":
        state = "done"
    elif status == "blocked":
        state = "blocked"
    elif not acceptance:
        state = "needs_acceptance"
    elif report is None:
        state = "needs_check"
    elif not report.get("passed"):
        state = "check_failed"
    elif not check_current:
        state = "stale_check"
    elif uncollected:
        state = "subtasks_pending"
    elif pending_evidence or not review_satisfied:
        state = "needs_evidence"
    elif status == "checks_passed":
        state = "ready_to_finish"
    else:
        state = "in_progress"

    actions: list[str] = []
    if status == "done":
        actions.append("任务已完成，无需继续")
    else:
        if not acceptance:
            actions.append(f"先补充验收标准：python3 .harness/run.py task accept {task_id} <验收...>")
        if blockers:
            actions.append("先处理阻塞：" + "；".join(str(b) for b in blockers))
        if uncollected:
            ids = ", ".join(str(item["id"]) for item in uncollected[:6])
            actions.append(f"收集或完成未收尾子任务：{ids}")
        if report is None:
            actions.append(f"运行 check：python3 .harness/run.py check {task_id}")
        elif not report.get("passed"):
            failed = [str(g.get("name")) for g in report.get("gates", [])
                      if isinstance(g, dict) and (g.get("exit_code") != 0 or g.get("timed_out"))]
            actions.append("修复失败的 gate 后重跑 check：" + (", ".join(failed) or "见 last_check"))
        elif not check_current:
            actions.append("代码/配置/验收/交接结果已变，重新运行 check")
        elif pending_evidence or not review_satisfied:
            if pending_evidence:
                actions.append("finish 前用 task evidence 记录必需证据：" + ", ".join(pending_evidence))
            if not review_satisfied:
                actions.append("完成带 --review-required 的子任务审查（写 review.md）并 collect")
        elif status == "checks_passed" and not uncollected and acceptance:
            actions.append("人工验收后执行 task finish <id> --summary <...>")
        elif not actions:
            actions.append(f"继续任务并运行 check：python3 .harness/run.py check {task_id}")

    last_check = None
    if report:
        last_check = {
            "id": report.get("id"), "at": report.get("at"), "passed": report.get("passed"),
            "source_unchanged": report.get("source_unchanged"),
            "gates": _gate_summary(report),
        }

    summary_bits = [f"状态：{status}"]
    if report:
        gates = report.get("gates") or []
        passed = sum(1 for g in gates if isinstance(g, dict) and g.get("exit_code") == 0
                     and not g.get("timed_out"))
        summary_bits.append(f"最近 check：{('通过' if report.get('passed') else '未通过')} ({passed}/{len(gates)} gates)")
        if not check_current:
            summary_bits.append("检查结果已过期")
    else:
        summary_bits.append("尚未 check")
    if subtasks:
        summary_bits.append(f"子任务 {len(subtasks) - len(uncollected)}/{len(subtasks)} 已 collect")
    if pending_evidence:
        summary_bits.append("待补证据 " + ", ".join(pending_evidence))
    if not review_satisfied:
        summary_bits.append("待独立审查")

    return {
        "schema_version": 1,
        "task_id": task_id,
        "as_of": task.get("updated_at"),
        "title": task.get("title"),
        "kind": task.get("kind"),
        "status": status,
        "owner": task.get("owner"),
        "acceptance": acceptance,
        "last_check": last_check,
        "check_is_current": check_current,
        "runs": {"total": len(runs), "latest": runs[-1] if runs else None},
        "subtasks": {"total": len(subtasks), "collected": len(subtasks) - len(uncollected),
                     "uncollected": uncollected},
        "pending_evidence": pending_evidence,
        "review_required": review_required,
        "review_satisfied": review_satisfied,
        "last_progress": {"at": task.get("last_progress_at"), "by": task.get("last_progress_by"),
                          "summary": task.get("last_progress_summary")},
        "last_handoff": task.get("last_handoff"),
        "next_steps": next_steps,
        "blockers": blockers,
        "state": state,
        "summary": "；".join(summary_bits),
        "next_actions": actions,
    }


def refresh_task_progress(root: Path, task: dict) -> dict:
    """Write progress.auto.json; called automatically after task state writes.

    The file is deliberately excluded from evidence_fingerprint (it is a
    projection, not acceptance evidence).
    """
    payload = build_task_progress(root, task)
    target = task_path(task["id"], AUTO_PROGRESS_NAME)
    data = encoded(payload)
    if read_bytes(root, target) != data:
        atomic(root, target, data)
    return payload
