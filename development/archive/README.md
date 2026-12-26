# 原始资料归档

这里保存 2026-12-17 ～ 2026-12-19 从工作区根目录迁入的原始设计稿、分析、审计与 demo 引导文档。
文件内容按原样保留（仅移动位置），因此可能包含**已被后续版本取代**的说法：

- 内置 skill/MCP 在 v0.4–v0.6 曾存在；**v0.7.0 已移除**。
- v0.7 之前的文档里 `project.md` “不刷新”的描述已过期；现在自动区刷新、人工补区保留。
- 旧文档中 `logs archive` 的“设计未实现”描述已过期；v0.9 已实现。
- demo 引导文档针对的是 v0.4/0.5 时的演示流程，现在 demo 已在 v0.10.0。

权威的当前文档在 `starlink-harness/development/releases/v0.4-preview.md` … `v0.10-harness-update.md` 和本目录上一级的
`HISTORY.md` / `DECISIONS.md` / `TODO.md`。

## 文件索引

| 文件 | 来源/日期 | 内容 |
|---|---|---|
| `ANALYSIS.md` | 2026-12-17 | LongHorizon-Harness 源码分析，早期参考研究 |
| `PLAN-01-项目感知Harness初始化.md` | 2026-12-18 | 项目感知 init/analyze 方案：profile/analysis/gaps |
| `PLAN-01-参考优秀实践分析.md` | 2026-12-18 | 多个开源 Harness 的机制对比与可借鉴点 |
| `PLAN-02-Harness能力扩展与目标结构.md` | 2026-12-18 | 旧版方案（已被 PLAN-02R 取代，曾建议移动 runs） |
| `PLAN-02R-Harness完整壳子规划-加法版.md` | 2026-12-18 | 权威的“加法版”完整壳规划；后续实现的主要依据 |
| `HARNESS-INSTALL-STRUCTURES.md` | 2026-12-18 | 各开源 harness 安装到业务仓库后的目录结构对比 |
| `HARNESS-V04-PREVIEW.md` | 2026-12-19 | v0.4 搭建结果（含当时的内置 skill/MCP 历史） |
| `HARNESS-MEMORY-OPTIMIZATION.md` | 2026-12-19 | “换人续接”场景下 memory 缺口与 P0 建议 |
| `HARNESS-TASK-HANDOFF.md` | 2026-12-19 | 跨开发者任务交接分析（progress/handoff/owner） |
| `HARNESS-LOGGING-DESIGN.md` | 2026-12-19 | run/events 双层日志设计、边界与后续优化（部分已被 v0.9 实现） |
| `HARNESS-AUDIT-v07.md` | 2026-12-19 | v0.7 全链路审计：已修复项与剩余设计边界 |
| `DEMO-USER-RUNBOOK.md` | 2026-12-19 | demo 初始化与模拟用户跑 bugfix 的手工 runbook（v0.4/0.5 视角） |
| `DEMO-FEATURE-WORKFLOW.md` | 2026-12-19 | 在 demo 中开发功能的命令行指南（旧版） |
| `demo-user-task.md` | 2026-12-19 | 模拟用户需求：修复登录密码被 trim |
| `demo-user-init.sh` | 2026-12-19 | 当时的一次性 demo init 脚本（其中的根路径相对于被移走前的位置） |
| `note.txt` | 2026-12-18 | 最初需求速记：task / 记忆 / 日志 / workflow / sub-agent 等 |

## v0.4–v0.10 文档在哪里

- 当前用户文档：`../v0.4-preview.md`、`../v0.5-memory.md`、`../v0.6-logs.md`、`../v0.8-auto-progress.md`、
  `../v0.9-log-rotation.md`、`../v0.10-harness-update.md`
- 版本记录：仓库根目录 `../../CHANGELOG.md`
- 迁移/清理记录：`../CLEANUP.md`
