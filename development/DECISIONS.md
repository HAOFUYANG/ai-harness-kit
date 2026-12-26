# 关键设计决策（ADR 摘要）

状态：生效中，除特别标注外。每次重大取舍都应先更新这里，再改代码/文档。

| 编号 | 决策 | 原因 / 后果 |
|---|---|---|
| D-001 | **加法优先，旧路径与数据语义不变** | 存量项目已经在用 `tasks/<id>/task.json`、`roles/*.md`、`workflows/*.md`、`tasks/<id>/runs/`、`subtasks/<id>/{handoff,result}.md` 等；规划初稿中移动 `runs`/新增 `subtask.json` 的提议被废弃。任何新能力只能新加文件/字段。 |
| D-002 | **`task.json` 是唯一的任务状态源** | `tasks/index.json`、`progress.auto.json`、`analysis` 均为派生文件，可重建。不要手写索引。 |
| D-003 | **证据先于自述：`check` + fingerprint** | 每个 gate 真实子进程运行，stdout/stderr 落入 run 目录；`check.json` 记录 exit_code/timed_out/seconds/fingerprint。`finish` 校验 fingerprint 仍有效。通过机械检查也不等于业务验收。 |
| D-004 | **项目分析是可重算的派生事实，不是猜测** | `analyze` 只读、不安装依赖、不执行项目命令。每个事实带 source/confidence；无测试/无 git/未实测列为 gaps，不把候选 gate 说成已验证。 |
| D-005 | **原 memory 已移除（v1.0.1）** | 不再生成 `.harness/memory/`，不再提供 memory CLI/提示。`analysis` 仍只表示可重算的项目事实；通用规范归 `standards/`，按 workflow/role 经 `task context` 选读。 |
| D-006 | **当前不内置 skill / MCP**（v0.7 起） | 用户要求。v0.4–v0.6 的 `.opencode/skills/harness-*`、`.opencode/opencode.jsonc`、`.harness/skills|mcp/index.json`、`mcp_server.py` 已移除。v0.3 原有 OpenCode commands/agents 与 Codex 任务入口保留。未来若恢复，只能是显式 opt-in 的新设计。 |
| D-007 | **自动任务进度是投影，不是证据** | `progress.auto.json` 随 `save_task` 自动更新，`state`/`next_actions` 是启发式。它不改变 validation status、不参与 `evidence_fingerprint`；`task progress` 按当前代码实时计算 `check_is_current`。 |
| D-008 | **日志分两层，路径不搬** | task 内 `runs/<run-id>/` 保留原始证据；`.harness/logs/events.jsonl` append-only 跨任务事件只存元数据。两者都不是 task.json 状态源；不移动到 `logs/runs/`。 |
| D-009 | **自动脱敏默认开启；脱敏不是绝对安全** | v0.6 写入时替换常见密码/token/private key/URL 密码/JWT/Bearer；`logs sanitize` 不留原文明文备份，防止二次泄漏。正则不是证明，仍要人工确认。 |
| D-010 | **日志轮转不删除状态与证据索引** | v1.0.1：`logs archive` 将旧 run 日志以纯文本目录归档（`.harness/logs/archive/<task>/<run-id>/`），events 轮转为普通 `.jsonl`；不生成 tar/zip/gzip。保留 `check.json` 与 `archived.json` 桩，保护 `last_check.id` 与最近 `keep_latest_runs` 个 run。默认不删除归档（`logs prune` 尚未实现）。 |
| D-011 | **更新调用新源的 upgrade，不创造第二套 installer** | `/harness-update` → source `harness.py upgrade --dry-run` 预检 → 正式 upgrade；更新前后对 protected snapshot（tasks/notes/events/project 人工区）比较必须一致。不自动 replace-modified/合并冲突；成功才写 source/last_update。 |
| D-012 | **固定更新槽位，项目数据不碰** | `.harness/run.py`、`.harness/manifest.json`、`.harness/update.json`、`harness-update` 入口、runtime 的 update.py 是更新契约。`.harness/update.json` 是项目持久数据，不覆盖。受保护数据详见 v0.10 文档。 |
| D-013 | **测试框架暂缓** | 用户明确尚未设计。demo 没有 test 脚本是已知 gap；doctor 如实提示，但不用它阻塞；`check` 只跑已配置 gates。 |
| D-014 | **标准库运行时，不代替用户调模型** | 无第三方 Python 依赖、无 API Key 必需；harness 不自行调用付费模型。原生 subagent/外部调度需要宿主能力，当前 `task delegate` 仅产出 handoff，不自动启动进程。 |
| D-015 | **失败不隐藏** | 冲突时停止并备份；gate 失败保留证据；日志写失败不让操作失败；更新失败留下 backup_id/rollback_hint；未执行/未验证必须明确说明。 |
| D-016 | **文件按归属分层，不把所有安装文件当一类** | `tier: core` 的 runtime 可替换；`default` 是可升级的只读默认、改过仍冲突；`custom` 用户所有、只增不删；`derived` 每次从源重算。这给后续角色/工作流能力新增留出稳定边界。 |
| D-017 | **自定义用单独目录和显式覆盖** | `.harness/custom/{roles,workflows}/*.json`；与内置同名必须 `"overrides": "<id>"`，没有标记就是冲突。默认文件路径为了兼容不搬家。 |
| D-018 | **step 的 uses 是声明，不是执行器** | step 支持结构化 `{id,title,description,roles,uses}`；引用 type 是开放命名空间（skill/mcp/doc/…）。Harness 只校验形状，不声称已调起 skill/MCP；执行由宿主授权。 |
| D-019 | **升级前先做定义 catalog 检查** | 无效 JSON、ID 冲突、未知角色在写任何文件前报出；升级后重建合并后的 index。自定义文件与 protected data 均不可被升级改动。 |

| D-020 | **上下文策略随 workflow，证据随任务** | quick 做 targeted just-in-time，bugfix 沿复现→日志→根因→回归，complex 先 survey 再定向深读。policy 是 prompt、task context 和 finish 校验的共同来源；证据必须带 source；摘要不是事实源，信息不足必须补读。 |
| D-021 | **规范进入 workflow/role 的上下文入口** | 标准包安装到 `.harness/standards/` 时只放 Markdown；workflow 的 `context_policy.standard_packs` 指向包，随 runtime 的 `standards_catalog.json` 按 workflow/role 选文档，`task context` 返回并合并 `standards.must_read`。规范只作指导与检查依据；原 hooks/gates/HTML/upstream skill 已移到 `development/standards-reference/`，不随包安装；memory 已移除。 |
| D-022 | **quick 是极简执行路径，不是缩小版 complex** | quick 用专属精简入口；plan 仅可选，不要求 delegate/独立 review/required evidence；标准只带设计总纲 + 1 份角色主规范，其余为 optional。跨模块、接口/数据迁移、安全权限等场景必须 `task reclassify` 到 complex。 |
| D-023 | **共享规则只有一个权威来源** | 通用协作规则只写 `.harness/CONTRACT.md`；role / workflow 文件只保留自身差异。删除 `.harness/prompts/shared/*.md` 及重复的 role 通用指南，避免同一规则重复进入 Context Pack。`prompts/` 仅保留参考模板。 |
| D-024 | **不再生成 analysis 主题文档** | `analyze` 只生成 `profile.json` 与 `project.md`；删除 `.harness/analysis/` 生成文档以及 workflow `analysis_topics`、role `context_topics` 的路由，避免目录启发式文档占用 Context Pack。 |
| D-025 | **新增 starlink-task 代码研发流程** | 新增 developer 角色与 `starlink-task` 工作流，覆盖前端/后端/全栈；用 `workflow.skill_files` 将 `.harness/skills/starlink-task/SKILL.md` 放入 `must_read`，步骤通过 `uses: skill:starlink-task` 声明 skill 接入。命令名由 workflow.command 指定为 `starlink-task`，不再强制 `harness-` 前缀。 |
| D-026 | **npm 入口与 OpenCode 全局 `/starlink-init`** | 以 `starlink-harness` npm 包提供 Node 启动器，转调包内 Python Harness；`postinstall` 写入 `~/.config/opencode/commands/starlink-init.md`，全局命令执行 `starlink-harness init --tools opencode`。`postinstall` 不覆盖非本包管理的同名命令；`--ignore-scripts` 时可用 `install-opencode-command` 补装。 |
| D-027 | **把 Harness 状态侧边栏做进同一 npm 包** | 新增 `./tui` 导出（只读 Harness 任务/证据/上下文面板 + `/harness-status`）；通过 `cli.json plugins` 加载（写入本包绝对安装目录，本地 tarball 可直接加载），`postinstall` 自动启用；不复制 `opencode-sidebar-tui` 的 sqlite、auth、provider budget、auto-todo，也不依赖鼠标；Windows 路径用 node:path；`STARLINK_NO_TUI=1` 可跳过，`uninstall-opencode` 清理 npm 10 不会自动移除的全局配置。 |
| D-028 | **统一命名为 starlink-harness** | 本地目录、GitHub 仓库、Python 项目名、CLI 主命令与文档统一为 `starlink-harness`；npm 包名沿用同一名称。保留 `ai-harness` CLI 兼容别名。 |
| D-029 | **编码工作流只保留 quick / complex 两档，并显式三级阅读** | 编码入口合并为 `starlink-task-quick`（minimal-just-in-time：只必读 project.md、brief、workflow/role prompt，不注入标准包、不生成 plan、不要求证据与独立审查，按 `escalate_if` reclassify）与 `starlink-task-complex`（survey-then-decide：必读 CONTRACT、plan、workflow skill 与角色规范必需项，要求四类证据与独立 review）；`context_policy` 用 `required_reads` / `reference_reads` / `deferred_reads` + `contract_read` 显式区分「一定读 / 需要时参考 / 默认不读」。旧 workflow id 通过 `LEGACY_WORKFLOW_ALIASES` 解析兼容历史任务，新建拒绝旧 id；upgrade 清理未修改的旧受管入口。 |
| D-030 | **仅支持 OpenCode，且不提供子任务 / 子 Agent 机制** | 用户明确不需要 subAgent/subTask 与多工具适配：删除 `delegate` / `collect` / `review` 命令、`subtasks` 状态与 `review_required` 强制、子任务与 review 展示、agent 适配文件、Claude / Codex / TRAE 入口与 TRAE 适配。角色由当前会话按 workflow 的 `steps` 顺序执行；旧任务的 `subtasks` 字段保留可读但忽略；升级清理未修改的旧受管文件并剥离 `CLAUDE.md` 受管块（保留用户文本）。 |
| D-031 | **只保留被真实消费的文件，删除说明性副本与全量派生索引** | 删除 prompts 模板目录、各目录 README、`roles/index.json` 与内置 complex skill；`workflows/index.json` 只保留 TUI 需要的摘要字段。规则正文以 `CONTRACT.md`、roles/workflows md 与规范包为准，说明文档留在仓库 `docs/`；升级按哈希清理未修改旧文件，不删除用户自定义文件。 |
| D-032 | **任务按当前 Git 分支归档，分支内按序号 + 时间 + 简称命名** | 任务 ID 即 `.harness/tasks/` 下的相对路径：`<分支>/<两位数序号>-<UTC时间>-<标题slug>`；分支名按段安全化，无 Git / detached HEAD 回退 `default`；显式 `--id` 与旧顶层任务目录保持兼容。`task.json.branch` 记录分支目录；索引、日志、进度与 TUI 均递归识别旧/新目录。 |

## 一直重申的边界

- 不是完整的 workflow 调度器：`loop` 有界；不提供子任务 / 子 Agent 调度。
- 不是跨机器锁：`owner` 只是协作约定。
- 不是“绝对安全”：日志脱敏是正则安全网；不要提交 `.env`/密钥/私有客户数据。
- 不包含 repo-wiki / 扩展执行引擎；未实现的 `extensions/`、`wiki/` 不再默认生成（v1.0.1）。未来若实现，页面归入 `analysis/pages/`，不另起顶层知识层。
- 不把 `progress.auto.json` 或 `analysis` 当作业务验收的充分证据。
