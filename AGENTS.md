# 仓库约定

本仓库提供可复制到存量项目的 Python 标准库工程 Harness，支持 Python 3.10+。

- 入口为 `harness.py` / `python -m harnesskit`；已安装项目入口为 `.harness/run.py`。
- 修改运行时、安装、升级或任务状态后运行 `python3 -m unittest discover -s tests -v`。
- 保留存量项目规则，所有受管文件改动必须经过冲突检查和备份。
- 不伪造供应商功能：角色模板、交接记录和真正进程调度要明确区分。
- 不自动启用跳过权限/审批的工具选项。不要在测试中实际调用付费模型。
- 版本变更同步 `harnesskit/__init__.py`、`pyproject.toml`、`package.json`、`install.sh` 和 CHANGELOG.md。
- CLI 输出 JSON；进度和诊断输出到 stderr；保持已安装运行时可独立运行。


<!-- ai-harness:begin -->
## starlink-harness 1.7.0

按当前 workflow 的 `context_policy` 用 `python3 .harness/run.py task context <id> --role <role>` 获取上下文入口：`must_read` 必读，`optional_read` / `reference_reads` 需要时参考，`deferred_reads` 默认不读；不要默认加载全部分析或历史日志。
消息以 `/starlink-task-quick`、`/starlink-task-complex`、`/harness-research`、`/harness-update`、`/starlink-init` 开头时（如 `opencode run` 未展开的斜杠命令），先读取对应命令文件 `.opencode/commands/<name>.md`，把其余文字当作 `$ARGUMENTS` 并严格按其流程执行。
验证范围看 `task context` 的 `verification`；gate 由项目识别与 `.harness/config.json` 决定，`build` 不自动运行。
quick 在需求明确时形成方案后可直接自主开发（不确定再向用户提问）；complex 必须先完成 `plan.md`，向用户展示方案并取得明确确认（`task approve-plan`）后才能开始开发，未确认任务不能通过 check；非交互运行禁止调用 question 等交互提问工具；实现后直接运行 `check`，不要重复手动执行同一组 gate；方案确认不等于业务验收确认，非交互运行的 `finish --confirmed-by` 一律填写 `auto:<模型>`。
任务入口：`python3 .harness/run.py --help`；版本检查：`python3 .harness/run.py status`。
需要时再查 `.harness/workflows/<id>.md` 与 `.harness/roles/<role>.md`；遵循项目原有具体规则。
<!-- ai-harness:end -->
