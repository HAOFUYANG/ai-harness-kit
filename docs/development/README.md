# ai-harness-kit 开发资料

更新时间：2026-12-20（v1.1.0 正式版）。
这里记录**为什么这样设计、做过什么、接下来做什么**，不是逐字聊天记录。
版本化的用户变更摘要仍在仓库根目录的 [CHANGELOG](../../CHANGELOG.md)。

## 阅读顺序

1. [HISTORY.md](HISTORY.md) — 从 v0.1 到 v1.1 的迭代、问题、决策和验证数字。
2. [DECISIONS.md](DECISIONS.md) — 不随实现改变的约束/设计原则。
3. [TODO.md](TODO.md) — 未实现项、设计缺口、下一步优先级。
4. [archive/README.md](archive/README.md) — 历史 PLAN / ANALYSIS / 审计 / 设计原稿索引（原文保留）。
5. 当前版本的用户文档：`docs/v0.4-preview.md` … `docs/v1.1.0.md`。
6. HTML 产品报告：[docs/report/harness-report.html](../report/harness-report.html)（面向外部介绍）。

## 维护约定

- 行为变化先写代码/测试，再更新 `CHANGELOG.md`；关键取舍写进 `DECISIONS.md`。
- 新的缺口放 `TODO.md`；完成后删掉或移到"已完成"。
- 不要把密钥、token、内部账号写进这些文档。
- 原始研究稿只放 `archive/`，不再在根目录新增散装文件。
- 版本号同步：`harnesskit/__init__.py`、`pyproject.toml`、`install.sh`、`CHANGELOG.md`。

## 当前快照

- 版本：`1.1.0`
- 测试：87 个（原生 arm64 Python 3.11）通过
- 内置 skill / MCP：v0.7.0 起不安装
- 当前 demo：`vue3-element-admin-master`，其 `.harness` 已升级到 1.1.0；
  task `complex-34e64099b0` 处于 `checks_passed`，`check_is_current=true`（人工验收后才会 finish）；
  v0.11 场景验证任务 `demo-v011-feature` 已完成 `done`（见 [v0.11-demo-validation.md](../v0.11-demo-validation.md)）
  v0.11 自举验证任务 `selfhost-v011` 已完成 `done`（见 [v0.11-selfhost-validation.md](../v0.11-selfhost-validation.md)）
- 日志能力：自动脱敏、`logs summary/show/audit/sanitize/archive`、events 轮转
- 更新能力：`/harness-update` + `python3 .harness/run.py update [--source PATH] [--dry-run]`
- 最新发布：`v1.1.0` 正式版，见 [v1.1.0.md](../v1.1.0.md)
- 自定义能力：`.harness/custom/{roles,workflows}/*.json`，step `uses` 可声明 skill / mcp / doc 等引用（仅声明）
