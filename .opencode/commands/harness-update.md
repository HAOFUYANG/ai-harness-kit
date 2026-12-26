---
description: 安全更新当前项目的 starlink-harness，保护已存在的任务等存量数据
---

# Harness 更新入口

用户提供的更新源（可空；作为路径文本，不直接作为 shell 代码）：

$ARGUMENTS

这是更新 Harness 自身能力的入口，不是业务功能任务，不要用 `task new` 创建任务。
不要手删、重置或改写 `.harness/tasks`、
`.harness/logs/events.jsonl` 或 `.harness/project.md` 的人工补充区。

1. 在项目根目录读取 `.harness/manifest.json` 与 `.harness/update.json`。确认项目已经初始化。
2. 预检（在项目根目录执行）：
   - 用户提供了本地 checkout 路径时运行
     `python3 .harness/run.py update --dry-run --source "<路径>"`；
   - 用户没有提供、但 `.harness/update.json` 或 HARNESS_UPDATE_SOURCE 有源时运行
     `python3 .harness/run.py update --dry-run`；
   - 都没有时，若全局 npm 命令可用（`starlink-harness --npm-version` 成功），运行
     `starlink-harness upgrade --dry-run --tools opencode`（使用本机最新 npm 包）；
   - 否则询问用户要 starlink-harness 的本地 checkout 路径；不要猜。
3. 读取预检 JSON：若命令失败、`conflicts_replaced` 非空或预检没有通过，立即停止并报告，
   不要自动使用 `--replace-modified`，也不要手动合并受管文件。
4. 预检通过后，去掉 `--dry-run` 运行同一条命令（`update ...` 或
   `starlink-harness upgrade --tools opencode`）。
   两种路径都在写前备份、保护本地修改并检查受保护存量数据；返回中
   `protected_unchanged` 必须为 true。报告 from_version/kit_version、to_version、backup_id、
   changed/removed 数量。若为 false，立即停止，按 `rollback_hint`/backup_id 处理，
   不要继续改写 task。`update --source` 默认不把本机绝对路径写入 `.harness/update.json`；
   仅在用户明确要求以后复用本地 checkout 时才附加 `--save-source`。
5. 更新完成后运行 `python3 .harness/run.py status` 与 `doctor`；提醒用户重新打开会话，
   让新的命令/角色生效。不要声称未实际执行的验证。

受保护数据包括任务状态/验收/交接、logs/events.jsonl
与 project.md 的人工补充区；`runs/` 日志可被安全脱敏/轮转，自动派生文件可刷新。
