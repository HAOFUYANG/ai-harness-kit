---
description: 把 Starlink Harness 初始化到当前项目（OpenCode）
---

<!-- starlink-harness:managed -->

运行 Starlink Harness 初始化，并打开生成的 OpenCode 入口：

!`starlink-harness init --tools opencode`

根据上面的输出向用户简短汇报：

- 初始化是否成功，安装的 Harness 版本是什么；
- 写入了哪些关键入口，以及现在可用的 `/starlink-task-quick`、`/starlink-task-complex`、`/harness-research`、`/harness-update`；
- 如果提示“项目已安装”，说明项目已经初始化；请用户确认是否升级，确认后由你先运行 `starlink-harness upgrade --tools opencode --dry-run` 检查，通过后再运行 `starlink-harness upgrade --tools opencode`；不要重复 init，也不要在出现本地修改冲突时自动加 `--replace-modified`；
- 如果提示缺少 Python 或命令不存在，原样给出错误和可执行的修复方法；
- 不要自动 commit、push，也不要手工改写 `.harness/manifest.json` 或 `.harness/runtime/`。

初始化完成后，请用户重新加载/重启 OpenCode 会话，再开始使用已安装的任务命令。
