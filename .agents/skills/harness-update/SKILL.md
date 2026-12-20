---
name: harness-update
description: 安全更新当前项目的 ai-harness-kit，保护已存在的 task/memory 等存量数据。
---

# Harness 更新入口

更新源路径来自本次用户消息中随技能提供的描述；如果消息里没有路径，就读取 `.harness/update.json` 的 source，仍没有则询问用户。

这是更新 Harness 自身能力的入口，不是业务功能任务，不要用 `task new` 创建任务。
不要手删、重置或改写 `.harness/tasks`、`.harness/memory`、`.harness/analysis/notes.md`、
`.harness/logs/events.jsonl` 或 `.harness/project.md` 的人工补充区。

1. 在项目根目录读取 `.harness/manifest.json` 与 `.harness/update.json`。确认项目已经初始化。
2. 预检：用户提供了更新源时先运行
   `python3 .harness/run.py update --dry-run --source "<路径>"`；
   没有提供、但 `.harness/update.json` 或 HARNESS_UPDATE_SOURCE 有源时运行
   `python3 .harness/run.py update --dry-run`。
   若完全没有更新源，询问用户要 ai-harness-kit 的本地 checkout 路径；不要猜。
3. 读取预检 JSON：若命令失败、`conflicts_replaced` 非空或预检没有通过，立即停止并报告，
   不要自动使用 `--replace-modified`，也不要手动合并受管文件。
4. 预检通过后，去掉 `--dry-run` 运行同一条 `python3 .harness/run.py update ...` 命令。
   更新由新源自己的 `harness.py upgrade` 完成；它会在写前备份并检查受保护内容。
   返回中 `protected_unchanged` 必须为 true；报告 from_version、to_version、backup_id、
   changed/removed 数量。若为 false，立即停止，按 `rollback_hint`/backup_id 处理，
   不要继续改写 task 或 memory。
5. 更新完成后运行 `python3 .harness/run.py status` 与 `doctor`；提醒用户重新打开会话，
   让新的命令/角色生效。不要声称未实际执行的验证。

受保护数据包括任务状态/验收/交接、memory 条目、analysis/notes.md、logs/events.jsonl
与 project.md 的人工补充区；`runs/` 日志可被安全脱敏/轮转，自动派生文件可刷新。
