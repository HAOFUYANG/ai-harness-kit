"""Derived, auto-updating task progress (not a second source of task state)."""
from __future__ import annotations

from pathlib import Path

from .storage import atomic, encoded, read_bytes
from .tasks import evidence_fingerprint, plan_approval_state, task_path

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

    acceptance = list(task.get("acceptance") or [])
    blockers = list(task.get("blockers") or [])
    next_steps = list(task.get("next_steps") or [])
    runs = list(task.get("runs") or [])
    status = task.get("status")
    workflow = {}
    try:
        from .definitions import load_catalog, resolve_workflow
        _resolved, workflow, _legacy = resolve_workflow(
            load_catalog(root), (task.get("workflow") or {}).get("id"))
        workflow = workflow or {}
    except (OSError, ValueError, KeyError, TypeError):
        workflow = {}
    policy = workflow.get("context_policy") or {}
    plan_approval = plan_approval_state(root, task)
    approval_pending = bool(plan_approval.get("required") and not plan_approval.get("approved"))
    recorded_evidence = task.get("evidence") if isinstance(task.get("evidence"), dict) else {}
    pending_evidence = [key for key in (policy.get("required_evidence") or [])
                        if key not in recorded_evidence]

    if status == "done":
        state = "done"
    elif status == "blocked":
        state = "blocked"
    elif not acceptance:
        state = "needs_acceptance"
    elif approval_pending:
        state = "needs_plan_approval"
    elif report is None:
        state = "needs_check"
    elif not report.get("passed"):
        state = "check_failed"
    elif not check_current:
        state = "stale_check"
    elif pending_evidence:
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
        if approval_pending:
            if not plan_approval.get("plan_ready"):
                actions.append("先编写开发方案 plan.md，并向用户提交方案请求确认；确认前不得开始实现")
            elif plan_approval.get("stale"):
                actions.append(
                    "plan.md 已变化，请重新向用户确认方案，再运行 "
                    f"task approve-plan {task_id} --confirmed-by <确认人/来源>"
                )
            else:
                actions.append(
                    "向用户提交 plan.md 方案并等待明确确认；确认后运行 "
                    f"task approve-plan {task_id} --confirmed-by <确认人/来源>，确认前不得开始实现"
                )
        else:
            if report is None:
                actions.append(f"运行 check：python3 .harness/run.py check {task_id}")
            elif not report.get("passed"):
                failed = [str(g.get("name")) for g in report.get("gates", [])
                          if isinstance(g, dict) and (g.get("exit_code") != 0 or g.get("timed_out"))]
                actions.append("修复失败的 gate 后重跑 check：" + (", ".join(failed) or "见 last_check"))
            elif not check_current:
                actions.append("代码/配置/验收已变，重新运行 check")
            elif pending_evidence:
                actions.append("finish 前用 task evidence 记录必需证据：" + ", ".join(pending_evidence))
            elif status == "checks_passed" and acceptance:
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
    if pending_evidence:
        summary_bits.append("待补证据 " + ", ".join(pending_evidence))
    if approval_pending:
        summary_bits.append("方案待用户确认")

    return {
        "schema_version": 1,
        "task_id": task_id,
        "as_of": task.get("updated_at"),
        "title": task.get("title"),
        "kind": task.get("kind"),
        "status": status,
        "owner": task.get("owner"),
        "acceptance": acceptance,
        "plan_approval": plan_approval,
        "last_check": last_check,
        "check_is_current": check_current,
        "runs": {"total": len(runs), "latest": runs[-1] if runs else None},
        "pending_evidence": pending_evidence,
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
