# TODO / 待办与未实现边界

最后更新：2026-12-22（v1.0.1）。
只列需要继续设计或实现的事项；“当前不做的”也明确写出，避免以后重复讨论。

## P1 — 下一阶段优先设计

- [ ] **Context Pack 剩余预算**
  - 已去除共享规则重复：通用规则只在 `.harness/CONTRACT.md`，删除 `.harness/prompts/shared/*.md`，role / workflow 只保留差异。
  - 删除 analysis 文档后，demo complex + architect 的 `must_read` 为 19 项、约 8.34 万字符；bugfix + architect 为 14 项、约 4.8 万字符。
  - 待设计：读取预算提示，以及 `optional_read` 的优先级和“为什么可能读”的说明。
- [ ] **role 没有进入主执行流程**
  - 除新 `starlink-task` 外，内置 workflow 的 `roles` 仍主要是建议名单；quick / complex / bugfix / research 的 `steps` 都没有 `roles`（字符串步骤），没有把步骤指派给角色。
  - 其他 workflow 的 `task context` 只有显式传 `--role` 才会加载角色 prompt；入口提示里只是 `<角色>` 占位。`starlink-task` 已先接入 step→role 和 developer skill，其他 workflow 尚未采用。
  - 待改：workflow steps 声明角色；`task context` 返回 step-role、按当前 role 过滤步骤并自动加载对应 role prompt；没有 role 时明确选择或默认 `lead`；补回归测试。
- [ ] **workflow / 标准定义变更与 check 快照**
  - `task_context` 实时读取 workflow、custom 定义和 standards catalog；这些定义不在 `evidence_fingerprint` 中。
  - 待设计：把任务采用的定义快照纳入指纹，或在定义变化时让旧 check 失效。
- [ ] **统一只读检索**
  - 现在只有 workflow/role 路由，没有 standards 的 keyword 查询；未被 policy 选中的规范文档不容易发现。
  - 待设计：只读 search 命令（内置/自定义 standards），不引入向量库。
- [ ] **custom 标准 catalog 深层校验**
  - 当前只校验顶层 schema、pack id、内置 id 冲突；documents / workflows / roles / quick_must_read 的类型和引用还未逐项验证。
  - 待设计：在 `load_catalog` / `doctor` 中报出结构化 issue，不留静默跳过。

- [ ] **测试框架设计**（用户明确暂缓，尚未设计）
  - 当前 demo 无 test 脚本；`doctor` 会一直提示 `missing-test`。不要把它当已解决。
  - 设计时要先决定：选型、初始测试、进入 gates 的方式、如何避免破坏现有门禁。
- [ ] **证据指纹与 harness 自身文件边界**
  - 现在 `source_fingerprint` 会包含 `.opencode/` 入口、`AGENTS.md` 等受管文件；
    每次 upgrade 修改 prompt/入口后，旧 `last_check` 会变 stale（demo 已多次重跑 check）。
  - 待决定：是否将 harness-owned 的 prompts/入口/AGENTS 排除出 source_fingerprint，同时保留业务代码/配置/验收的严格校验。
- [ ] **跨机协作与 owner 可信度**
  - `task claim` 只写 owner，没有 lock/lease/强校验；多人并发写 task.json / events.jsonl 冲突靠 Git 人工解。
  - 待设计：claim/lease 的有效期、branch 绑定、冲突时拒绝或 rebase 策略。
- [ ] **Workflow/SubAgent 真正调度**
  - `task delegate` 当前只写 handoff，不会启动外部 agent；`loop` 也不管理 subagent。
  - 待设计：宿主能力抽象、并发/隔离（worktree）、结果校验、取消与回收。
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
  - 自定义 workflow 可通过 `task new <id>` 使用；尚未自动生成 `.opencode/.claude/.agents` 的 `/harness-<id>` 命令/agent 文件。
- [ ] **旧任务目录的可读名称迁移**
  - v1.1.0 只对新任务使用可读命名；旧任务不会自动改名。若要批量迁移需更新 task.json.id、任务路径、证据引用并保留旧 ID 别名。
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
- 测试框架（用户尚未设计）。
- 自动调用付费模型。
- 自动合并冲突、自动 `--replace-modified`。
- 自动删除 archive 中的证据（没有 `prune` 前）。

## 已完成（别重复做）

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

## 关联文档

- [HISTORY.md](HISTORY.md)、[DECISIONS.md](DECISIONS.md)
- [HARNESS-AUDIT-v07.md](archive/HARNESS-AUDIT-v07.md)（审计发现）
- [HARNESS-LOGGING-DESIGN.md](archive/HARNESS-LOGGING-DESIGN.md)、
  [v0.9-log-rotation.md](releases/v0.9-log-rotation.md)
- [v0.10-harness-update.md](releases/v0.10-harness-update.md)
- [v0.11-update-layers.md](releases/v0.11-update-layers.md)
