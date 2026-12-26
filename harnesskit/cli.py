"""Command line interface; all project mutations take one exclusive lock."""
import argparse
import base64
import json
from pathlib import Path
import sys

from . import __version__
from .install import doctor, install, status
from .storage import HarnessError, apply, digest, encoded, locked, read_bytes, read_json
from .tasks import (
    accept, approve_plan, check, check_plan, checkpoint_task, claim_task, finish,
    identifier, load_progress, load_task, loop, new_task, next_task,
    reclassify, record_evidence, task_context,
)
from .templates import TOOLS


def parser():
    result = argparse.ArgumentParser(prog="starlink-harness", description="多工具工程 Harness、任务与有界 Loop")
    result.add_argument("--version", action="version", version=__version__)
    result.add_argument("--project", default=".", help="目标项目目录，默认为当前目录")
    commands = result.add_subparsers(dest="command", required=True)
    for name in ("init", "upgrade"):
        command = commands.add_parser(name, help="安装项目能力" if name == "init" else "安全升级项目能力")
        command.add_argument("--tools", nargs="+", choices=TOOLS, help="默认全部；升级时保留已安装工具")
        command.add_argument("--dry-run", action="store_true")
        command.add_argument("--source", type=json.loads, help="安装脚本提供的 Git 来源 JSON（repository/ref/commit）")
        command.add_argument("--replace-modified", action="store_true", help="显式覆盖冲突的受管内容，先备份")
        command.add_argument("--allow-downgrade", action="store_true",
                             help="显式允许安装低于项目 manifest 的版本（会先备份）")
        command.add_argument("--refresh-gates", action="store_true",
                             help="用当前项目识别结果重建 .harness/config.json 的 gates（会先备份）")
    commands.add_parser("status", help="查看 CLI/项目版本及受管文件变更")
    commands.add_parser("doctor", help="检查配置、门禁与工具可用性")
    analyze = commands.add_parser("analyze", help="只读扫描当前项目并生成 project profile / project.md")
    analyze.add_argument("--refresh", action="store_true",
                         help="重新扫描并更新 profile.json / project.md（默认即刷新；保留参数用于显式表达）")
    analyze.add_argument("--dry-run", action="store_true", help="只显示将写入的文件，不修改项目")
    update = commands.add_parser("update", help="用外部 harness 源码更新本项目，保护 task 等存量数据")
    update.add_argument("--source", help="新的 starlink-harness checkout 路径")
    update.add_argument("--dry-run", action="store_true", help="只预检，不修改项目")
    update.add_argument("--save-source", action="store_true",
                        help="将本地更新源路径写入 .harness/update.json（默认不保存，避免本机绝对路径进入仓库）")
    logs = commands.add_parser("logs", help="查看任务运行日志、审计并脱敏")
    logs_subs = logs.add_subparsers(dest="logs_command", required=True)
    logs_summary = logs_subs.add_parser("summary", help="一览任务最近检查、交接与事件")
    logs_summary.add_argument("--task", dest="task_id")
    logs_show = logs_subs.add_parser("show", help="查看某个任务的某次 run 及其文件/检查")
    logs_show.add_argument("task_id")
    logs_show.add_argument("--run", dest="run_id")
    logs_audit = logs_subs.add_parser("audit", help="扫描旧日志是否疑似包含敏感值")
    logs_audit.add_argument("--task", dest="task_id")
    logs_sanitize = logs_subs.add_parser("sanitize", help="对已有运行日志/提示词做脱敏")
    logs_sanitize.add_argument("--task", dest="task_id")
    logs_sanitize.add_argument("--dry-run", action="store_true")
    logs_archive = logs_subs.add_parser("archive", help="归档超出保留策略的旧 run 日志并轮转事件")
    logs_archive.add_argument("--task", dest="task_id")
    logs_archive.add_argument("--run", dest="run_id")
    logs_archive.add_argument("--dry-run", action="store_true")
    scan = commands.add_parser("scan", help="批量识别多个项目应用的版本")
    scan.add_argument("paths", nargs="+", help="明确指定的项目根目录")
    restore = commands.add_parser("restore", help="恢复一次安装/升级备份；有后续修改则拒绝")
    restore.add_argument("backup_id")
    task = commands.add_parser("task", help="创建、续接与验收任务")
    subs = task.add_subparsers(dest="task_command", required=True)
    new = subs.add_parser("new")
    new.add_argument("kind", help="工作流程 id：内置 starlink-task-quick/starlink-task-complex/research，或 .harness/custom/workflows/<id>.json")
    new.add_argument("title")
    new.add_argument("--id")
    new.add_argument("--accept", action="append", default=[], help="可重复的验收标准")
    new.add_argument("--depends-on", action="append", default=[], help="依赖的 task id，可重复")
    new.add_argument("--priority", choices=("high", "normal", "low"), default="normal")
    new.add_argument("--tag", action="append", default=[], help="任务标签，可重复")
    subs.add_parser("list")
    show = subs.add_parser("show")
    show.add_argument("id")
    acceptance = subs.add_parser("accept")
    acceptance.add_argument("id")
    acceptance.add_argument("criteria", nargs="+")
    complete = subs.add_parser("finish", help="调用方确认业务验收与交付物后执行")
    complete.add_argument("id")
    complete.add_argument("--summary", required=True)
    complete.add_argument("--confirmed-by", dest="confirmed_by", default=None,
                          help="记录确认业务验收的人或来源；非交互运行请如实填写（如 auto:<模型>）")
    subs.add_parser("next", help="按依赖/状态/优先级推荐下一个任务")
    progress = subs.add_parser("progress", help="读取任务 progress.json 与交接记录列表")
    progress.add_argument("id")
    context = subs.add_parser("context", help="按 workflow/role 生成紧凑的 Context Pack 索引")
    context.add_argument("id")
    context.add_argument("--role")
    evidence = subs.add_parser("evidence", help="记录任务完成所需的来源证据")
    evidence.add_argument("id")
    evidence.add_argument("key")
    evidence.add_argument("--source", required=True)
    evidence.add_argument("--summary", required=True)
    plan_approval = subs.add_parser("approve-plan", help="记录用户对开发方案 plan.md 的明确确认")
    plan_approval.add_argument("id")
    plan_approval.add_argument("--confirmed-by", dest="confirmed_by", required=True,
                               help="确认方案的人或来源（非交互运行无法取得确认时不要伪造）")
    plan_approval.add_argument("--summary", default="")
    reclass = subs.add_parser("reclassify", help="因范围扩大切换到更严格的工作流")
    reclass.add_argument("id")
    reclass.add_argument("kind")
    reclass.add_argument("--reason", required=True)
    claimed = subs.add_parser("claim", help="记录任务的协作者 owner")
    claimed.add_argument("id")
    claimed.add_argument("--by", required=True)
    claimed.add_argument("--force", action="store_true")
    checkpoint = subs.add_parser("checkpoint", help="写结构化进度并追加交接记录")
    checkpoint.add_argument("id")
    checkpoint.add_argument("--summary", required=True)
    checkpoint.add_argument("--by")
    checkpoint.add_argument("--owner")
    checkpoint.add_argument("--done", action="append", default=[])
    checkpoint.add_argument("--verified", action="append", default=[])
    checkpoint.add_argument("--not-done", dest="not_done", action="append", default=[])
    checkpoint.add_argument("--blocker", dest="blockers", action="append", default=[])
    checkpoint.add_argument("--next", dest="next_steps", action="append", default=[])
    checkpoint.add_argument("--branch")
    checkpoint.add_argument("--commit", dest="head_commit")
    handoff = subs.add_parser("handoff", help="记录 checkpoint 并设置新的 owner")
    handoff.add_argument("id")
    handoff.add_argument("--to", required=True)
    handoff.add_argument("--by")
    handoff.add_argument("--summary", required=True)
    handoff.add_argument("--done", action="append", default=[])
    handoff.add_argument("--verified", action="append", default=[])
    handoff.add_argument("--not-done", dest="not_done", action="append", default=[])
    handoff.add_argument("--blocker", dest="blockers", action="append", default=[])
    handoff.add_argument("--next", dest="next_steps", action="append", default=[])
    handoff.add_argument("--branch")
    handoff.add_argument("--commit", dest="head_commit")
    verification = commands.add_parser("check", help="执行配置的质量门禁")
    verification.add_argument("id")
    verification.add_argument("--dry-run", action="store_true",
                              help="只显示本次将运行/跳过的 gate 与可用性，不执行")
    runner = commands.add_parser("loop", help="受限 worker → 验证 → 反馈循环")
    runner.add_argument("id")
    runner.add_argument("--worker", required=True, help='JSON argv；通过 stdin 传入提示词，也支持 {prompt} 文件占位符')
    runner.add_argument("--rounds", type=int)
    runner.add_argument("--timeout", type=int, help="每轮 worker 超时秒数；gate 使用自身超时")
    return result


def restore(root, backup_id):
    identifier(backup_id)
    backup = read_json(root, f".harness/backups/{backup_id}.json")
    changes = {}
    for name, record in backup["files"].items():
        data = read_bytes(root, name)
        before = base64.b64decode(record["before"], validate=True) if record["before"] is not None else None
        actual = digest(data) if data is not None else None
        before_hash = digest(before) if before is not None else None
        if actual not in (record["after_hash"], before_hash):
            raise HarnessError(f"备份后文件有变化，拒绝覆盖：{name}")
        changes[name] = before
    return {"restored": backup_id, "undo_backup_id": apply(root, changes)}


def _guarded_upgrade(root, args):
    from .update import protected_snapshot
    if args.dry_run:
        result = install(root, args.tools, True, True,
                         args.replace_modified, args.source, allow_downgrade=args.allow_downgrade,
                         refresh_gates=args.refresh_gates)
        result["protected_unchanged"] = None
        return result
    before = protected_snapshot(root)
    result = install(root, args.tools, True, False,
                     args.replace_modified, args.source, allow_downgrade=args.allow_downgrade,
                     refresh_gates=args.refresh_gates)
    after = protected_snapshot(root)
    unchanged = before["sha256"] == after["sha256"]
    result["protected_unchanged"] = unchanged
    result["protected"] = {"files": after["files"], "sha256": after["sha256"]}
    if not unchanged:
        result["ok"] = False
        result["error"] = "受保护任务/笔记在升级后发生变化；请检查 backup_id 对应备份并人工恢复"
        if result.get("backup_id"):
            result["rollback_hint"] = f"python3 .harness/run.py restore {result['backup_id']}"
    return result


def execute(args, root):
    if args.command == "init":
        return install(root, args.tools, False, args.dry_run,
                       args.replace_modified, args.source, allow_downgrade=args.allow_downgrade,
                       refresh_gates=args.refresh_gates)
    if args.command == "upgrade":
        return _guarded_upgrade(root, args)
    if args.command == "restore":
        return restore(root, args.backup_id)
    if args.command == "status":
        return status(root)
    if args.command == "doctor":
        return doctor(root)
    if args.command == "logs":
        from . import logs as logs_module
        if args.logs_command == "summary":
            return logs_module.summarize_logs(root, args.task_id)
        if args.logs_command == "show":
            return logs_module.show_logs(root, args.task_id, args.run_id)
        if args.logs_command == "audit":
            return logs_module.audit_logs(root, args.task_id)
        if args.logs_command == "sanitize":
            return logs_module.sanitize_logs(root, args.task_id, dry_run=args.dry_run)
        if args.logs_command == "archive":
            return logs_module.archive_logs(root, args.task_id, args.run_id,
                                            dry_run=args.dry_run)
        raise HarnessError("未知 logs 命令")
    if args.command == "analyze":
        from .analysis import run_analyze
        return run_analyze(root, dry_run=args.dry_run)
    if args.command == "update":
        from .update import update_harness
        return update_harness(root, args.source, dry_run=args.dry_run, save_source=args.save_source)
    if args.command == "scan":
        results = []
        for path in args.paths:
            project = Path(path).expanduser().resolve()
            try:
                results.append({"project": str(project), **status(project)})
            except (HarnessError, OSError) as exc:
                results.append({"project": str(project), "error": str(exc)})
        return results
    if args.command == "check":
        if args.dry_run:
            return check_plan(root, args.id)
        return check(root, args.id)
    if args.command == "loop":
        try:
            worker = json.loads(args.worker)
        except ValueError as exc:
            raise HarnessError("--worker 需要合法的 JSON argv 数组") from exc
        return loop(root, args.id, worker, args.rounds, args.timeout)
    if args.task_command == "new":
        if not args.title.strip() or any(not a.strip() for a in args.accept):
            raise HarnessError("标题或验收标准不能为空")
        return new_task(root, args.kind, args.title, args.id, args.accept,
                        depends_on=args.depends_on, priority=args.priority, tags=args.tag)
    if args.task_command == "show":
        return load_task(root, args.id)
    if args.task_command == "list":
        from .storage import manifest, safe
        manifest(root)
        safe(root, ".harness/tasks/.probe")
        folder = root / ".harness/tasks"
        return [load_task(root, path.parent.relative_to(folder).as_posix())
                for path in sorted(folder.rglob("task.json"))]
    if args.task_command == "accept":
        return accept(root, args.id, args.criteria)
    if args.task_command == "finish":
        return finish(root, args.id, args.summary, confirmed_by=args.confirmed_by)
    if args.task_command == "next":
        return next_task(root)
    if args.task_command == "progress":
        task = load_task(root, args.id)  # validates task id & installed schema
        from .progress import build_task_progress
        handoffs = sorted(path.name for path in
                          (root / f".harness/tasks/{args.id}/handoffs").glob("H-*.md"))
        return {"task_id": task["id"], "progress": load_progress(root, args.id),
                "derived": build_task_progress(root, task), "handoffs": handoffs}
    if args.task_command == "context":
        return task_context(root, args.id, args.role)
    if args.task_command == "evidence":
        return record_evidence(root, args.id, args.key, args.summary, args.source)
    if args.task_command == "approve-plan":
        return approve_plan(root, args.id, args.confirmed_by, args.summary)
    if args.task_command == "reclassify":
        return reclassify(root, args.id, args.kind, args.reason)
    if args.task_command == "claim":
        return claim_task(root, args.id, args.by, force=args.force)
    if args.task_command == "checkpoint":
        return checkpoint_task(
            root, args.id, args.summary, by=args.by, owner=args.owner,
            done=args.done, verified=args.verified, not_done=args.not_done,
            blockers=args.blockers, next_steps=args.next_steps,
            branch=args.branch, head_commit=args.head_commit,
        )
    if args.task_command == "handoff":
        return checkpoint_task(
            root, args.id, args.summary, by=args.by, handoff_to=args.to,
            done=args.done, verified=args.verified, not_done=args.not_done,
            blockers=args.blockers, next_steps=args.next_steps,
            branch=args.branch, head_commit=args.head_commit,
        )
    raise HarnessError("未知命令")


def main(argv=None):
    args = parser().parse_args(argv)
    root = Path(args.project).expanduser().resolve()
    read_only = args.command in ("status", "doctor", "scan") or (
        args.command in ("init", "upgrade") and args.dry_run) or (
        args.command == "analyze" and args.dry_run) or (
        args.command == "update" and args.dry_run) or (
        args.command == "check" and args.dry_run) or (
        args.command == "logs" and args.logs_command in ("summary", "show", "audit")) or (
        args.command == "logs" and args.logs_command == "sanitize" and args.dry_run) or (
        args.command == "logs" and args.logs_command == "archive" and args.dry_run) or (
        args.command == "task" and args.task_command in ("show", "list", "next", "progress", "context"))
    try:
        if read_only or args.command == "update":
            # update invokes the new source's own CLI, which takes its own lock.
            output = execute(args, root)
        else:
            with locked(root):
                output = execute(args, root)
        print(json.dumps(output, ensure_ascii=False, indent=2))
        if args.command in ("status", "doctor") and output["drift"]:
            return 1
        if args.command == "check" and args.dry_run and not output.get("runnable", True):
            return 1
        if args.command == "check" and not args.dry_run and not output["passed"]:
            return 1
        if args.command == "loop" and output["reason"] != "checks_passed":
            return 1
        if args.command in ("upgrade", "update") and output.get("ok") is False:
            return 1
        if args.command == "scan" and any("error" in item or item.get("drift") for item in output):
            return 1
        return 0
    except (HarnessError, OSError, UnicodeError, ValueError, KeyError, TypeError) as exc:
        print(f"starlink-harness: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("starlink-harness: 已中断；已完成的轮次及日志保留，可重新运行", file=sys.stderr)
        return 130
