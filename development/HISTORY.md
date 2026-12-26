# 开发历史

这份文档按“问题 → 决策 → 改动 → 验证”记录迭代，而不是重复 CHANGELOG 的条目。
当前发布 **v1.7.0**（2026-12-26），165 个 Python + 8 个 Node 测试通过；1.4.0 增加多生态验证识别与门禁选择、build 不参与自动验证及 OpenCode 实测修复，1.4.1 修复发布一致性、升级输出字段、doctor profile 误报与指纹快照问题，1.5.0 明确 quick 自主开发与 complex 方案确认（`plan-confirm` / `task approve-plan` / `plan_approval` 校验），1.6.0 清理过度定制化的企业规范文档并在任务与命令步骤序号后标注 quick/complex 模式，1.7.0 修复 1.6.0 执行分析发现的确认标识、重复 gate、question 工具、文档级技术栈降级与 update 路径持久化问题。

任务按分支归档（2026-12-26）：自动任务 ID 改为 `<分支>/<序号>-<UTC时间>-<简称>`，同一分支序号递增；无 Git / detached HEAD 回退 `default`，显式 `--id` 与旧顶层目录兼容；索引、日志、进度与 TUI 支持嵌套任务目录；103 tests。
清理冗余文件（2026-12-26）：删除 prompts 模板目录、说明性 README、roles/index.json 与内置 complex skill（并入 workflow），workflows/index.json 瘦身为 TUI 摘要；升级按哈希清理旧文件保留自定义文件；101 tests。
移除子任务/子代理并收缩为仅 OpenCode（2026-12-26）：删除 delegate/collect/review 命令、subtasks 状态与校验、subagent_policy、agent 适配文件与 TUI/progress 展示；移除 Claude、Codex、TRAE 适配与入口（.claude、.agents/skills、CLAUDE.md 受管块、trae 规则），升级清理未修改旧文件并剥离 CLAUDE.md 受管块；全量 101 个测试通过。
工作流合并与三级阅读（2026-12-26）：编码入口合并为 `starlink-task-quick` / `starlink-task-complex`（`research` 保留），`context_policy` 增加 `reference_reads` 与 `contract_read`，`task context` 按三级阅读精简 `must_read` / `optional_read`；旧 id 任务经 `LEGACY_WORKFLOW_ALIASES` 兼容，upgrade 清理未修改的旧受管入口；新增 `test_v14_workflow_consolidation.py` 并重写 `test_v12_context.py`，全量 102 个测试通过。
角色绑定（2026-12-26）：内置 workflow（quick / complex / bugfix / research / starlink-task）步骤全部声明 `roles`；`task context` 返回当前角色参与的 `steps` 与 `steps_total`，省略 `--role` 默认 `lead`（无 `lead` 取首个角色）并自动加载其 prompt。
指纹边界（2026-12-26）：`source_fingerprint` 排除 manifest 受管文件，`AGENTS.md` / `CLAUDE.md` 只计受管标记块之外的项目内容；upgrade 不再让已通过的 check 失效。
门禁口径（2026-12-26）：`analyze` 生成的 `profile.json` / `project.md` 以 `config.json` 实际配置的 gates 为准，`doctor` 增加 `profile.gates_stale`。

上下文去重（2026-12-22）：共享规则统一到 `.harness/CONTRACT.md`，删除 `.harness/prompts/shared/*.md`，role / workflow prompt 仅保留差异；quick 必读继续收紧，complex 仍保留重流程。
删除 analysis 主题文档（2026-12-22）：保留 `profile.json` / `project.md`，移除 `.harness/analysis/`、workflow `analysis_topics` 与 role `context_topics`；doctor 的 `analysis` 字段改为 `profile`。
新增 starlink-task 代码研发入口（2026-12-22）：developer 角色读取 workflow skill，支持前端/后端/全栈；新增 workflow.command 自定义入口名为 starlink-task。

## 时间线总览

| 版本 | 主要能力 | 测试数（累计） | 关键来源 |
|---|---|---:|---|
| v0.1–v0.3 | 基础安装/恢复、任务、角色/工作流、gates、bounded loop、install.sh | — | 原有 CHANGELOG |
| v0.4.0 | 项目感知分析、索引、事件日志、memory/prompts 骨架、任务依赖/优先级、review | 52 | PLAN-01、PLAN-02R |
| v0.5.0 | memory CLI 生命周期、task claim/checkpoint/handoff/progress | 58 | HARNESS-MEMORY-OPTIMIZATION、HARNESS-TASK-HANDOFF |
| v0.6.0 | 日志写入自动脱敏、`logs` 查看/审计/清洗、`.harness/.gitignore` | 64 | HARNESS-LOGGING-DESIGN |
| v0.7.0 | 移除内置 skill/MCP（按用户要求）、升级清理旧文件、修复 project.md 摘要过期 | 64 | 用户决策、HARNESS-AUDIT-v07 |
| v0.8.0 | 自动任务进度 `progress.auto.json`、`task progress derived` | 67 | HARNESS-AUDIT-v07 第 4 项 |
| v0.9.0 | 日志归档轮转 `logs archive`、events 轮转、retention 配置 | 74 | HARNESS-LOGGING-DESIGN、v0.9 设计 |
| v0.10.0 | `/harness-update`、`run.py update`、protected snapshot | 79 | 用户提出的更新机制问题 |
| v0.11.0 | 文件归属层（core/default/custom）、自定义角色/工作流、step 引用 | 84 | 更新机制会影响后续角色/workflow 扩展 |
| v1.0.0 | 首个正式版；整理名称 starlink-harness、文档与验证记录 | 84 | 用户发布 v1.0.0 |
| v1.0.1 | 日志归档改为纯文本，不生成 zip/gzip/tar 文件 | 84 | 行内规范禁止压缩文件上传 GitLab |
| v1.1.0 | 可读 task / run / subtask 名称；保留旧 ID 兼容 | 87 | 用户反馈任务目录名不友好 |
| v1.2.0 | workflow 级 context_policy、task context/evidence/reclassify、finish 校验、loop 反馈预算 | 91 | 用户要求 quick/bugfix/complex 执行机制真正区分 |
| v1.0.1 后续 | 编码 workflow 合并为 starlink-task-quick / starlink-task-complex + 三级阅读、旧入口清理 | 102 | 用户反馈 quick 模式并不 quick，要求重新设计编码工作流与阅读策略 |
| v1.0.1 后续 | 移除子任务/子代理机制，仅保留 OpenCode 适配 | 101 | 用户明确不需要 subAgent/subTask，并要求只保留 OpenCode 配置 |
| v1.0.1 后续 | 任务按当前 Git 分支归档（分支/序号-时间-简称）并清理冗余文档索引 | 103 | 用户要求任务跟随分支目录、清理冗余文件 |
| v1.3.0 | 仅 OpenCode、workflow 合并与三级阅读、移除子任务/子代理、分支任务命名、冗余清理、npm 升级保护 | 105 Python + 8 Node | 1.3.0 发布整理 |
| v1.4.0 | 多生态验证识别（Node/Java/Python）、stage/cwd/produces、build 跳过、前端仅静态检查、OpenCode 实测修复 | 143 Python + 8 Node | 1.4.0 发布与全流程验证 |
| v1.4.1 | 1.4.0 发布一致性与文档修复、upgrade 版本字段、doctor/profile digest 收窄、project.md 快照指纹、gates-unverified 过滤 | 150 Python + 8 Node | 第二轮问题追查修复 |
| v1.7.0 | 区分方案/验收确认、禁止重复 gate 与 question 工具、文档级技术栈降级、默认不保存 update 绝对路径、steps number/display | 165 Python + 8 Node | 1.6.0 执行问题分析修复 |
| v1.6.0 | 清理 8 份过度定制化的企业规范文档；workflow/命令/task context 步骤序号标注 quick/complex/research 模式 | 161 Python + 8 Node | 用户要求清理企业内部定制规范并标注当前模式 |
| v1.5.0 | quick 自主开发（不确定再问）；complex 强制先方案后开发，`plan-confirm` + `task approve-plan` + `plan_approval` 校验与进度状态 | 158 Python + 8 Node | 用户要求区分 quick/complex 确认流程 |

## 1. 起点（v0.1–v0.3）

已有基础是：项目级 `.harness`，任务在 `.harness/tasks/<id>/task.json`，真实检查在
`tasks/<id>/runs/<run-id>/`，九种角色、四种 workflow、质量门禁和 bounded loop；
`install.sh` 支持固定版本下载/安装，manifest/status 记录来源并支持备份恢复。
这些“旧结构就是地基”的事实是后面所有设计的边界。

## 2. 调研与方案（v0.4 之前）

- 研读了 LongHorizon-Harness 等开源项目（`archive/ANALYSIS.md`、`archive/PLAN-01-参考优秀实践分析.md`）。
- 形成两版规划：
  - 初版 `PLAN-02` 曾想移动 `tasks/<id>/runs` 到 `logs/runs`、增加独立 subtask 状态文件；
  - **被 `PLAN-02R`（加法版）取代**：所有旧路径、旧数据源和旧命令语义必须保留。
    后来的实现都遵循这个“加法版”原则。
- `PLAN-01` 提出项目感知的 init：扫描仓库生成实际分析、门禁候选、风险与 gap，
  而不是一套所有项目通用的空模板。

## 3. v0.4：项目感知 Harness 壳

解决：安装后的 `.harness` 只有模板，没有当前项目的真实事实。

做了什么：

- `analyze`：只读扫描 package.json 等；生成 `.harness/profile.json` 与 `analysis/*.md`。
  识别 stacks/runtime/commands，挑出安全的 gates（`--fix`/`--write` 脚本不入 gate，写入 risks）。
  生成 gaps：无测试、无 git、gates 待实测。
- 生成 `roles/index.json`、`workflows/index.json`、`tasks/index.json`、`logs/events.jsonl`；
  任务新增 `depends_on / priority / tags / workflow`，新增 `task next`。
- 新增 memory/prompts/extensions/wiki 骨架（此时还是空骨架）。
- 任务 `delegate --review-required`、`task review`、`collect` 的 review 校验。
- 当时还实现了 6 个内置 skill 和内置 MCP（**v0.7 按用户要求移除**）。
- 修复一版 `project.md` 的“自动摘要不更新”问题，后由 v0.7/v0.8 完善（见后）。

验证：测试从原 v0.3.1 基线增至 52，`development/releases/v0.4-preview.md` 记录。

## 4. v0.5：记忆与跨人交接

解决：任务之间、任务中断后只有 `context.md` 手写文本，没有可检索的经验/决策，也没有结构化交接。

- 新增 `memory` CLI：`add/list/search/show/approve/supersede/stale`；
  `lesson` 使用 `L-xxxx`，`decision` 使用 `ADR-xxxx`；状态为
  `candidate → active → stale/superseded`；默认 search 只搜索 active。
- 新增 `task claim / checkpoint / handoff / progress`：
  `progress.json` 留存人工进度，`handoffs/H-xxxx.md` 只追加；`task.json` 记录
  `owner / last_progress_* / next_steps / blockers / last_handoff`。
- `progress.json`/`handoffs/` 排除出 `evidence_fingerprint`，所以 checkpoint 不会让旧 check 失效。
- 当时还新增 `harness-memory` 内置 skill 和 MCP 工具（**v0.7 移除**）。

验证：58 个测试，覆盖 memory 生命周期、checkpoint 指纹和 review。

## 5. v0.6：日志安全与可读性

解决：gate/worker/prompt 日志可能含敏感信息；共享前靠人工检查不可守。

- 默认在写入时自动脱敏 `gate-*.log / worker.log / prompt.md / check.json / worker.json` 的
  常见 password/token/API key/private key/JWT/Bearer/URL 密码；用 `[REDACTED:KIND]` 替换。
- 新增 `logs summary / show / audit / sanitize`；`doctor` 增加 risks 审计。
- `logs sanitize` 故意不生成原文明文备份（避免在 backups 里第二次泄漏）；
  `init/upgrade` 会生成 `.harness/.gitignore`（忽略 `backups/`、`.lock/`）。
- 更新 `.harness/logs/README.md` 的旧默认文档会按哈希安全迁移，不覆盖自定义版本。

当时也保留了内置 MCP 的日志工具，后在 v0.7 删除。

验证：64 测试。

## 6. v0.7：移除内置 skill/MCP + 审计修复

用户在“先不要内置 skill 和 mcp”的要求下：

- 不再安装 `.opencode/skills/harness-*`、不生成 `.harness/skills/index.json`、
  `.harness/mcp/index.json`、`.opencode/opencode.jsonc`；删除 `mcp_server.py` 与 `mcp-server` CLI。
- **升级会自动 retire 旧 v0.4–v0.6 的内置文件**；用户自写 skill 与自定义配置不动。
- 保留 v0.3 原有的 task commands/agents 与 Codex `.agents/skills/harness-*`（它们不是本版移除的
  “内置 skill”）。
- 审计发现并修复：`analyze --refresh` 后 `.harness/project.md` 自动摘要仍旧
  （旧逻辑只在缺文件或 0.3 占位符时生成）。新逻辑刷新自动区、保留 `## 人工补充区`；
  若用户自定义结构则不覆盖；`doctor` 提示摘要过期。

验证：64 测试，demo 升级 dry-run=0、内置产物确认删除。

## 7. v0.8：自动任务进度

用户指出“checkpoint/context 只靠人手写”是缺口，要求改成自动。

- `save_task` 在每次任务状态写入后自动生成 `.harness/tasks/<id>/progress.auto.json`，
  内容包括：state、last_check、check_is_current、子任务 collected 数、blockers、next_actions、summary。
- `task progress <id>` 返回手工 progress + live `derived`；`progress.auto.json` 是 task.json 的投影，
  **不是验收证据**，不参与 `evidence_fingerprint`。
- 状态值：`needs_acceptance` / `needs_check` / `check_failed` / `stale_check` /
  `subtasks_pending` / `ready_to_finish` / `blocked` / `in_progress` / `done`。
- `upgrade` 为旧任务补齐自动进度；只改源码不跑任何 task 命令时磁盘快照可能落后，
  但 `task progress` 会按当前 fingerprint 实时计算。
- 用户明确：**测试框架先不考虑，尚未设计**；因此不把无测试视为本轮缺陷。

验证：67 测试。

## 8. v0.9：日志轮转/归档

- 设计并实现 `logs archive [--dry-run] [--task] [--run]`。
- 旧 run 的 `gate-*.log/worker.log/prompt.md/worker.json` 压缩到
  `.harness/logs/archive/<task>/<run>.tar.gz`；run 目录保留 `check.json` + `archived.json` 桩。
- 永不归档 `last_check.id` 与最新 `keep_latest_runs` 个 run；`task.json.runs` 不删 id。
- 配置 `logging.retention`：`enabled / keep_latest_runs / compress_after_days / keep_days /
  max_runs_per_task / max_total_mb / max_events_mb / archive_dir`；
  年龄阈值取 `compress_after_days` 与 `keep_days` 较小值。
- `events.jsonl` 超过 `max_events_mb` 会被 gzip 轮转，有 archive index（sha256）。
- `check` 结束自动尝试 archive；失败只 warning，不影响 check 结果。
- 明确尚未实现：`logs prune`、archived events 查询、失败 run 更长保留、archive 写后完整性复验。

验证：74 测试。

## 9. v0.10：`/harness-update` 安全更新

用户提出：项目已经 init 后，harness 能力继续更新时，如何不清理/污染存量 task、memory，
且能持续获得新能力。

- 新增 `.opencode/commands/harness-update.md`（Claude/Codex 也有对应入口），
  CLI：`python3 .harness/run.py update [--source PATH] [--dry-run]`。
- 更新编排不是第二套 installer：它调用**新 source 的 `harness.py upgrade`**（先 `--dry-run` 预检，
  再正式），复用已有冲突/备份逻辑。
- 升级前后做 `protected_snapshot`：覆盖 tasks（排除 runs/index/progress.auto）、memory 条目、
  analysis/notes.md、logs/events.jsonl、project.md 人工补充区；必须完全一致。
  不一致时返回 `ok:false + backup_id + rollback_hint`，不保存 source。
- 成功后才把 source 与 last_update 写入 `.harness/update.json`；该文件是固定的更新槽位。
- 永不自动 `--replace-modified`，不自动合并冲突。
- 第一版仅支持本地 source checkout；远程 Git URL/自动下载未实现。
- 更新后因 AGENTS/prompt 等文件变化，旧 check 指纹会过期；demo 在升级后重跑 check 恢复 `ready_to_finish`。

验证：79 测试。`development/releases/v0.10-harness-update.md` 有完整说明。

## 10. v0.11：文件归属层与自定义定义

用户提出更新机制要为后续“角色/工作流能力新增”留出位置（step 里可能新增 skill/mcp 引用）。

- manifest 文件记录新增 `tier`：`.harness/runtime/**` 与 `.harness/run.py` 属于 core，可安全替换；
  其余默认内容属于 default，用户改过仍然冲突。v0.10 的 manifest 读入后也能升级。
- 新增 `.harness/custom/roles|workflows/*.json` 用户层。`load_catalog(root)` 把 builtin + custom
  合并；custom 文件不在 manifest 中，从不会覆盖/删除；覆盖内置 ID 必须写 `override`。
- `workflows` 的 step 变成结构化对象（id/title/description/uses），默认 workflow 自动生成 step id。
  `uses` 可声明 `skill`、`mcp`、`doc` 等引用，type 为开放命名空间；**只校验形状，不自动执行**。
- `roles/index.json` / `workflows/index.json` 是合并后的 derived index，带 `origin` / `overrides`；
  自定义工作流用 `task new <id>`，自定义角色用 `task delegate <id>`。
- `doctor` 增加 definitions 摘要与 warning；有无效 JSON / 重名 / 未知角色时 install 在写入前停止。
- 测试：新增 4 个 v0.11 测试 + 1 个自举回归测试，全套 84 通过。
- demo 场景验证：自定义角色/流程 + 页面小需求端到端交付 + 更新冲突/core drift 预检，见 [v0.11-demo-validation.md](validation/v0.11-demo-validation.md)。
- 自举验证：`.harness` 0.3.1 → 0.11.0，自配 unit-tests/byte-compile/cli-help gates；在 `selfhost-v011` bugfix 任务里修复 doctor 的 `no-gates` / `missing-test` 误报；4 个新 v0.11 测试 + 1 个自举回归测试，全套 84 通过。见 [v0.11-selfhost-validation.md](validation/v0.11-selfhost-validation.md)。

## 11. v1.0.0：正式版

- 版本 1.0.0 发布；工程、产品与 CLI 名为 `starlink-harness`（`ai-harness` 保留兼容别名）。
- 文档改版为“starlink-harness · 产品说明与使用指南”；删去“好在哪”对比 tab，压缩页头，保留概览/能力/执行机制/操作手册/工程结构/版本记录。
- 更新版本号、CHANGELOG、README 与 docs；重命名引用与路径，保留历史验证日志里的旧路径证据。
- 全量 84 tests 通过；demo 与 self-host `.harness` 均升级到 1.0.0，status.drift=[]。

## 12. v1.0.1：日志归档改纯文本

- 用户规范禁止 zip / gzip 等压缩文件上传 GitLab，旧 `logs archive` 的 tar.gz/.gz 设计不再使用。
- 旧 run 日志原样复制到 `.harness/logs/archive/<task>/<run-id>/`，保留 check.json 与 archived.json 桩；
  events.jsonl 超阈值时切成普通 `.jsonl` 文件。
- retention 新字段 `archive_after_days`；旧 compress_after_days/keep_days 兼容读取。
- 删除 `gzip` / `tarfile` 代码；重写 tests/test_log_archive.py 检查无 .gz/.zip 且 plain-files 可读。
- 全量 84 tests 通过。

## 13. v1.1.0：可读的 task / run / subtask 命名

- 任务默认 ID 使用 `YYYYMMDD-<workflow>-<slug>-<4hex>`；run 使用
  `<3位序号>-<UTC时间>-check-<4hex>`；subtask 使用 `<2位序号>-<role>-<slug>-<4hex>`。
- `_slugify` 保留中文，大小写/标点/空白规范化为连字符；`identifier` 允许 Unicode 字母。
- 显式 `--id`、旧任务 ID 和旧目录继续可用；不做自动批量重命名。
- 新增 `tests/test_v11_naming.py`（3 tests），全量 87 tests 通过。

## 14. v1.2.0：workflow 级上下文策略与证据

- quick 变为 minimal-just-in-time，bugfix 为 evidence-first，complex 为 survey-then-decide；每个 workflow 有
  `strategy`、`search_scope`、`analysis_topics`、`required_reads`、`deferred_reads`、`required_evidence`、`escalate_if`。
- 所有角色不再统一要求读全部 analysis；需要先用 `task context <id> --role ...` 看 Context Pack。
- `finish` 现在校验 required_evidence 和 complex 的独立 review 子任务；`task evidence` 记录来源证据；
  `task reclassify` 允许 quick 扩大后切换 complex；loop 只回灌失败 gate 尾部（2k/gate、总 6k）。
- 新测试 `tests/test_v12_context.py`；全量 92 tests 通过。
- demo 三场景（quick 刷新按钮、bugfix 排行取消筛选、complex URL 状态同步）由 OpenCode 完成并验收，见 [v1.2-demo-validation.md](validation/v1.2-demo-validation.md)。

## 15. 本轮“开发日志整合”

根目录原有 PLAN/ANALYSIS/HARNESS-* 设计稿、审计稿、demo 引导手工文档已移入本节目录的
`archive/`。根目录清理后只剩两个工程和一个 HTML 报告。迁移与清理记录见 `CLEANUP.md`。

## 经验与教训

- **先确认“旧数据是地基”**：最初想移动 `runs/` 的方案被撤回；路径兼容优先于整齐。
- **任务状态与派生内容分离**：`task.json` 说“是什么状态”；`progress.auto.json` 只是投影；
  `runs/` 是证据；`memory/` 是经验。混在一起会导致误判和指纹噪音。
- **日志安全默认化**：让用户手工审查不现实；但正则脱敏不是绝对安全，仍需保留“边界”说明。
- **不要只加不问**：用户要求移除内置 skill/MCP 后，升级要能自动清理旧产物，未识别自定义内容要保留。
- **更新不能只有“升级”**：要预检、受保护数据前后校验、source 记忆、可回滚的 backup id。
- **测试很重要**：测试数能证明改动可控，但 demo 项目暂未设计测试框架，要如实区分“门禁通过”与“业务正确”。
- **自检要动态**：项目摘要、日志、进度如果不随状态更新就会误导；`doctor` 的 stale 提示和 `task progress`
  的实时 derived 能缓解。
