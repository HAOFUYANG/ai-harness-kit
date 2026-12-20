# Harness update

- 入口：`/harness-update <source>` 或 `python3 .harness/run.py update --source <checkout>`。
- 更新源、上次成功更新记录：`.harness/update.json`（本项目持久数据，升级不覆盖）。
- 更新前可 `--dry-run`；它调用新源自己的 `harness.py upgrade`。
- 不要手改 `.harness/tasks`、`.harness/memory` 或受管文件；升级会校验 protected_unchanged。
