# TODO / 待办与未实现边界

最后更新：2026-12-26（v1.7.0）。
只列需要继续设计或实现的事项；“当前不做的”也明确写出，避免以后重复讨论。

## P1 — 下一阶段优先设计

- [ ] **Context Pack 剩余预算**
  - 已去除共享规则重复：通用规则只在 `.harness/CONTRACT.md`，删除 `.harness/prompts/shared/*.md`，role / workflow 只保留差异。
  - 2026-12-26 已合并编码 workflow 并引入三级阅读：`starlink-task-quick` 的 must_read 只约 3.2k 字符（4 项），`starlink-task-complex` 各角色 must_read 约 1.2万–3.6万字符（9–12 项，含契约、plan、角色 prompt、skill 与角色规范）。
  - 待设计：读取预算提示，以及 `optional_read` 的优先级和“为什么可能读”的说明。
- [ ] **workflow / 标准定义变更与 check 快照**
  - `task_context` 实时读取 workflow、custom 定义和 standards catalog；这些定义不在 `evidence_fingerprint` 中。
  - 待设计：把任务采用的定义快照纳入指纹，或在定义变化时让旧 check 失效。
- [ ] **统一只读检索**
  - 现在只有 workflow/role 路由，没有 standards 的 keyword 查询；未被 policy 选中的规范文档不容易发现。
  - 待设计：只读 search 命令（内置/自定义 standards），不引入向量库。
- [ ] **custom 标准 catalog 深层校验**
  - 当前只校验顶层 schema、pack id、内置 id 冲突；documents / workflows / roles 的类型和引用还未逐项验证（`quick_must_read` 已随工作流合并移除）。
  - 待设计：在 `load_catalog` / `doctor` 中报出结构化 issue，不留静默跳过。

- [ ] **测试框架设计**（用户明确暂缓，尚未设计）
  - 当前 demo 无 test 脚本；`doctor` 会一直提示 `missing-test`。不要把它当已解决。
  - 设计时要先决定：选型、初始测试、进入 gates 的方式、如何避免破坏现有门禁。
- [ ] **跨机协作与 owner 可信度**
  - `task claim` 只写 owner，没有 lock/lease/强校验；多人并发写 task.json / events.jsonl 冲突靠 Git 人工解。
  - 待设计：claim/lease 的有效期、branch 绑定、冲突时拒绝或 rebase 策略。
- [ ] **日志轮转后续**
  - 已实现：`logs archive`、`events` 轮转、retention 配置、`archived_run_count`。
  - 待实现：`logs prune`（真正删除旧归档）、archived events 查询、`logs tail/follow`、失败 run 更长保留、archive 写后完整性复验与崩溃残留清理。
  - 进一步：`logs show` 目前无法直接读取被归档的 `worker.json`（`worker` 返回 null）、`check.json.gates[].log` 仍指向被归档的日志。
- [ ] **`/harness-update` 的远程更新**
  - 当前只支持本地 `--source` checkout；未实现 Git URL/自动下载/版本 channel。
  - 可加 `--check`（只预检）、对 protected diff 给出具体路径、自动回滚辅助。
- [ ] **能力引用（uses）的解析与宿主执行**
  - v0.11 已支持 step `uses` 的 shape 校验与声明（skill/mcp/doc/…），但未验证外部能力是否存在，也没有自动执行、权限或结果回收。
  - 待设计：宿主 capability 发现、授权/确认、引用解析失败时的降级、结果证据如何进入 check。
- [ ] **自定义 workflow 的自动入口**
  - 自定义 workflow 可通过 `task new <id>` 使用；尚未自动生成 `.opencode/commands/harness-<id>.md` 命令文件。
- [ ] **旧任务目录的分支迁移**
  - 新任务按 `<分支>/<序号>-<时间>-<简称>` 归档；旧顶层任务目录保持原名可读。若要批量迁移到分支目录需更新 task.json.id、证据路径与旧 ID 别名。
- [ ] **旧自定义文件的迁移**
  - v0.10 以前手放在 `.harness/roles/`、`.harness/workflows/` 的非内置文件目前只是保留，并不会自动进入合并索引；需提示用户迁到 `.harness/custom/*.json`。
- [ ] **日志脱敏范围**
  - 目前仅 run 目录写入/清洗；`context.md`、`task.json.last_check`（旧数据）、handoffs 等可能含敏感文本的文档不自动脱敏。
  - `logs audit` 不扫描 archive 内容；不保证漏报率。

## P2 — 后续能力

- [ ] 标准包 hooks/gates 自动接入：当前只安装规范正文、索引与 context-map；原始覆盖率脚本仍是参考，不自动注册。
- [ ] repo-wiki / 扩展执行模型：尚未实现；v1.0.1 已移除默认的 `wiki/` / `extensions/` 空占位。未来实现时再设计独立的知识页面位置，不新增顶层知识目录。
- [ ] `check.started` / `run.started` 事件；run 对比与失败原因聚合。
- [ ] `task next` 的调度更强（按 `check_is_current`/owner/任务依赖）；目前是简单依赖+优先级启发式。
- [ ] 日志/报告中的 `worker` 工具调用与 token 使用——当前不记录，且需要隐私与成本权衡。
- [ ] `profile.json` 的输入 digest 不含 `AGENTS.md` / `CLAUDE.md`（有意排除以避免安装时 stale）；
  项目规则改动后需人工 `analyze --refresh` 才反映。
- [ ] 文档中的历史版本发布 URL 仍可能是旧 tag；发布流程需要更新。
- [ ] Windows/跨平台路径与日志归档测试覆盖（当前核心测试在 macOS arm64 Python 3.11 跑）。

## 明确暂不做（本阶段）

- 内置 skill 与内置 MCP（v0.7 起移除；若恢复，需要重新设计并显式 opt-in）。
- 子任务 / 子 Agent 调度与多工具适配（Claude / Codex / TRAE）：2026-12-26 已按用户要求彻底移除，仅在明确需要时重新设计。
- 测试框架（用户尚未设计）。
- 自动调用付费模型。
- 自动合并冲突、自动 `--replace-modified`。
- 自动删除 archive 中的证据（没有 `prune` 前）。

## 已完成（别重复做）

- 2026-12-26 quick/complex 开发确认流程（1.5.0）：quick 需求明确时形成方案后可自主开发、无需等待确认，仅在不确定/取舍/高风险时提问；complex 新增 `plan-confirm` 步骤与 `plan_approval` 校验，必须先完成 `plan.md` 并由用户明确确认（`task approve-plan`）后才能开发，未确认/模板方案/方案变更后 `check` 与 `loop` 拒绝执行，非交互运行停在方案阶段；`task context`/`progress.auto.json` 返回 `plan_approval` 与 `needs_plan_approval`；`tests/test_v18_plan_approval.py` 8 项。
- 2026-12-26 执行问题修复（1.7.0）：命令/workflow/CONTRACT 区分方案确认与业务验收确认，非交互交付填 `auto:<模型>`；禁止重复手动执行 gate，统一以 `check` 为证据；非交互禁止调用 question 工具；标准包改为文档级 stack 降级（通用文档保留 must_read）并清理 stack_mismatch 标签；`update --source` 默认不持久化绝对路径并新增 `--save-source`；`task context` steps 增加 `number`/`display`；`tests/test_v20_fixes.py` 3 项并更新 `test_update.py`（165 tests）。
- 2026-12-26 标准包清理与模式标注（1.6.0）：删除 `enterprise-harness` 中 8 份过度定制化文档（概设模板、aPaaS 架构/技术栈、组织 API、AntD/UI 基线、JUnit 单测基线、内部项目初始化），保留 7 份通用规范与索引；`general-principles-standard.md` 去除企业概设模板依赖；`workflow`/命令/`task context` 步骤序号后标注 `[quick]`/`[complex]`/`[research]`，`task context` 的 `workflow` 与每个 step 返回 `mode`；`tests/test_v19_standards_mode.py` 3 项（161 tests）。

- 2026-12-26 第二轮全流程追查修复（1.4.1）：对齐并打 `v1.4.0` 源码 tag、修正文档版本引用与安装链接；`upgrade` 返回 `ok/project_version/from_version/to_version`；profile `input_digest` 只覆盖文件清单与 manifest/config，普通源码编辑不再误报过期；`evidence_fingerprint` 忽略 `project.md` 自动摘要行；`doctor` 在已有通过 check 覆盖当前 gates 时隐藏 `gates-unverified`；安装/发布文档补充 npm 12 `allowScripts`、npm 缓存、staged publish/approve；`tests/test_v17_fixes.py` 7 项覆盖（150 tests）。

- 2026-12-26 多生态验证识别与门禁选择：前端只做静态检查（typecheck/lint/style/format，暂不生成单测/E2E/build）；Node 后端/Java（Maven/Gradle）/Python（uv/poetry/.venv、ruff/mypy/pyright/pytest/unittest）按真实项目配置探测并生成带 `stage`/`cwd`/`produces` 的候选 gate；`build` 在每个内置 workflow 统一跳过并写入 `check.json.skipped_gates`；quick/complex 运行同一组非 build gate；`task context.verification`、`check --dry-run`、`gates_policy.allow_empty`、自定义 `context_policy.check_stages`、旧自动候选自动迁移与 `upgrade --refresh-gates`；运行产物指纹忽略、门禁默认环境变量与 `unavailable` 诊断；`tests/test_v16_verification.py` 24 项覆盖。
- 2026-12-26 OpenCode 全流程实测修复：`.git/HEAD` 直读分支（不再依赖 git 子进程）、项目锁 5s 退避等待与持有者诊断、`context.md` 等记录文档不计入 `evidence_fingerprint`、`finish --confirmed-by` 确认记录、workflow prompt 不再重复列入 `must_read`（内嵌 brief）、标准包按 `profile.json` 技术栈降级、未展开斜杠命令的 AGENTS/CONTRACT 兜底、`.harness/.gitignore` 忽略 `__pycache__`/`*.pyc` 且 runtime 不写字节码。
- v0.4 项目分析/索引、任务依赖/优先级/审查。
- v0.5 claim/checkpoint/handoff/progress（memory 已在 v1.0.1 移除）。
- v0.6 自动脱敏；logs 查看/审计/清洗；.harness/.gitignore。
- v0.7 移除内置 skill/MCP；project.md 摘要刷新修复。
- v0.8 progress.auto.json 自动进度；task progress derived。
- v0.9 logs archive/events 轮转。
- v0.10 `/harness-update` 本地 source 更新与 protected snapshot。
- v0.11 文件归属层（manifest tier）、`.harness/custom/` 自定义角色/工作流、step `uses` 引用、合并索引、自定义定义校验与 doctor definitions。
- v1.0.1 标准包 / 自定义标准包 / context 覆盖、quick 轻量化、移除 memory / wiki / extensions。
- v1.0.1 上下文去重：CONTRACT 作为唯一共享规则来源，删除 shared prompts，role / workflow 仅保留自身差异。
- v1.0.1 删除 `analysis/` 主题文档和 `analysis_topics` / `context_topics` 路由；`analyze` 只保留 `profile.json` 与 `project.md`。
- v1.0.1 `analyze` 生成的 `profile.json` / `project.md` 以 `config.json` 实际配置的 gates 为准；`doctor` 增加 `profile.gates_stale`。
- v1.0.1 内置 workflow（quick / complex / bugfix / research / starlink-task）步骤全部绑定 `roles`；`task context` 返回并过滤 `steps`，省略 `--role` 默认 `lead`（无 `lead` 用首个角色）并加载其 prompt。
- v1.0.1 `source_fingerprint` 排除 manifest 受管文件；`AGENTS.md` / `CLAUDE.md` 只计受管标记块之外的项目内容，upgrade 不再让旧 check 失效。
- v1.0.1 编码 workflow 合并为 `starlink-task-quick`（最小按需）与 `starlink-task-complex`（先调查后决策），`research` 保留；`context_policy` 新增 `reference_reads` / `contract_read` 三级阅读；旧任务 id 通过 `legacy_from` 兼容，`upgrade` 清理未修改的旧受管入口；`test_v12_context.py` 重写、新增 `test_v14_workflow_consolidation.py`（102 tests）。
- v1.0.1 移除子任务 / 子 Agent 机制与 Claude / Codex / TRAE 适配，仅保留 OpenCode；`delegate`/`collect`/`review` 命令、`subtasks` 状态、`subagent_policy`、agent 适配文件与旧入口块清理（103 tests）。
- v1.0.1 清理冗余文件：删除 prompts 模板、说明性 README、roles/index.json 与内置 complex skill，workflows/index.json 精简为 TUI 摘要；升级按哈希安全清理旧生成文件。
- v1.0.1 任务按当前 Git 分支归档：自动 ID `<分支>/<序号>-<UTC时间>-<简称>`，分支内序号递增，无 Git/detached 回退 default，旧任务/显式 --id 兼容（103 tests）。

## 关联文档

- [HISTORY.md](HISTORY.md)、[DECISIONS.md](DECISIONS.md)
- [HARNESS-AUDIT-v07.md](archive/HARNESS-AUDIT-v07.md)（审计发现）
- [HARNESS-LOGGING-DESIGN.md](archive/HARNESS-LOGGING-DESIGN.md)、
  [v0.9-log-rotation.md](releases/v0.9-log-rotation.md)
- [v0.10-harness-update.md](releases/v0.10-harness-update.md)
- [v0.11-update-layers.md](releases/v0.11-update-layers.md)
