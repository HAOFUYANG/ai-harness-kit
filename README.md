# starlink-harness

面向 Claude Code、Codex、OpenCode、TRAE 的项目研发工程工具。通过一套轻量 Harness（上下文、规则、角色、工作流、验收门禁）和有界 Loop（执行、验证、反馈、再执行），让新项目和存量项目获得可续接、可审查的交付流程。

当前版本 **1.0.1（正式版）**，Python **3.10+**，运行时只使用标准库，无需 API Key 或安装第三方 Python 依赖。AI 模型与 CLI 由项目自行配置。

## npm 全局安装（OpenCode `/starlink-init`）

前提：Node.js 18+、Python 3.10+。npm 包名为 `starlink-harness`。

```bash
npm install -g starlink-harness

cd /path/to/business-project
opencode
```

在 OpenCode 会话中输入 `/starlink-init`，即可把 Harness 初始化到当前项目。
npm 的 `postinstall` 会在 `~/.config/opencode/commands/starlink-init.md` 写入全局命令；
如果没写入，运行 `starlink-harness install-opencode-command`。
初始化后的任务入口由 `.opencode/commands/` 和 `.opencode/agents/` 提供。

`postinstall` 还会把本包的安装目录加入 OpenCode 的全局 TUI 插件配置（因此本地
tarball 安装也能加载），重启后在
Harness 项目显示只读的 `HARNESS` 状态侧边栏：当前任务、workflow、check 是否过期、
待补证据、review、子任务和 session 上下文用量。也可以只用键盘输入 `/harness-status`
查看相同状态。它不读 OpenCode 的 sqlite / auth 文件，不调用 git / 网络 / shell，
只读取当前目录的 `.harness/` 和宿主已有 API。

不需要 TUI 时：

```bash
STARLINK_NO_TUI=1 npm install -g starlink-harness
starlink-harness uninstall-opencode-tui
```

卸载前先清理全局命令和 TUI 配置，再卸载包：

```bash
starlink-harness uninstall-opencode
npm uninstall -g starlink-harness
```

更完整的参数、目录定位、卸载和已初始化项目的升级方式见
[docs/installation.md](docs/installation.md)。

## 目录边界

- `harnesskit/`、`harness.py`、`install.sh`、`pyproject.toml`：用户安装和运行 Harness 的代码。
- `docs/`：只放用户使用说明。
- `development/`：只放 Harness 维护者自用的开发记录、验证、报告和历史归档，不安装到业务项目。
- `standards/`：供用户项目引用的规范包。
- `.harness/`：本仓库自身运行 Harness 的状态。

## 1.0.1 正式版

本版整合 v1.0.0 之后的改动（开发阶段曾用 1.1.0 / 1.2.0 编号）：

- `quick`、`bugfix`、`complex` 使用不同的 `context_policy`：最小按需、证据优先、先调查后决策；
- `task context` 输出紧凑 Context Pack；`task evidence` 记录带来源证据；`finish` 校验证据与复杂任务独立审查；
- `task reclassify` 支持任务范围扩大后切换 workflow；loop 仅回灌失败 gate 的日志尾部（总量 6000 字符预算）；
- 新任务/运行/子任务使用可读目录名（中文 slug 保留），旧 ID 与显式 `--id` 兼容；
- 日志归档改为纯文本目录与 `.jsonl` 轮转，不生成 zip / gzip / tar；
- 92 个自动化测试通过；三场景 demo 验证见 [development/validation/v1.2-demo-validation.md](development/validation/v1.2-demo-validation.md)。
- 安装企业标准包到 `.harness/standards/enterprise-harness/`：workflow 的 `context_policy.standard_packs` 与内置 `standards_catalog.json` 按 workflow/role 选读，`task context` 返回 `standards.must_read`；项目自己的规范包放 `.harness/custom/standards/<pack-id>/`，路由写 `.harness/custom/standards_catalog.json`。
- 移除未实现的 `.harness/wiki/`、`.harness/extensions/` 默认占位和不再使用的 memory 功能（文件/CLI/提示/校验）；项目事实留在 `profile.json` / `project.md`，规范留在 `standards/`。
- 移除 `.harness/analysis/` 的生成主题文档及 `analysis_topics` / `context_topics` 引用；`analyze` 只生成 `profile.json` 和 `project.md`。
- `quick` 改为轻量执行：专属入口提示、不强制计划文档、标准只带“设计总纲 + 1 份角色主规范”，其余进 optional；跨边界则 `task reclassify` 到 complex。
- 新增 `starlink-task` 代码研发流程与 `/starlink-task` 命令：`developer` 按需承担前端、后端或全栈实现，读取 `.harness/skills/starlink-task/SKILL.md` 并接入 `uses: skill:starlink-task` 声明。

设计说明见 [development/releases/v1.0.1.md](development/releases/v1.0.1.md)；开发阶段的细化记录保留在
[development/releases/v1.1.0.md](development/releases/v1.1.0.md)、[development/releases/v1.2.0.md](development/releases/v1.2.0.md)。

## 1.0.0 正式版

- 首个正式版，整合 v0.4–v0.11 的能力：项目分析、任务协议、角色/工作流、质量门禁、受限循环、记忆、交接、日志脱敏/归档、安全更新与恢复。
- 保留 v0.11.0 的文件格式与命令语义；文件归属分层（core/default/custom）与自定义角色/工作流为后续扩展入口。
- 84 个自动化测试通过；包含 demo 场景验证与 starlink-harness 自举验证。
- 工程目录、分发包名与 CLI 均为 `starlink-harness`；`ai-harness` 保留为兼容别名。
- 详细发布说明见 [development/releases/v1.0.0.md](development/releases/v1.0.0.md)。

## 0.11.0 本地预览：文件归属层与自定义角色/工作流

- 默认文件与用户文件分开：manifest 文件记录新增 `tier: core | default`；`.harness/custom/` 是用户层，升级不覆盖。
- 自定义角色：`.harness/custom/roles/<id>.json`；自定义工作流：`.harness/custom/workflows/<id>.json`。两者会并入 `roles/index.json` / `workflows/index.json`，带 `origin` 和 `overrides`。
- 与内置同名要明确写 `"overrides": "<id>"`；没有写就是 `id-collision`，升级在写入前停止。
- workflow 的 `steps` 支持对象 `{id,title,description,roles,uses}`；`uses` 可声明 `skill` / `mcp` / `doc` 等引用（字符串或对象）。它们只是能力引用声明，**不自动执行**；`type` 是开放命名空间，方便以后扩展。
- 升级先校验自定义定义、比较旧/新默认清单与 ID 冲突；core 文件被本地改过时会备份后还原并报告 `core_files_restored`。自定义文件永不删除。
- `doctor` 新增 `definitions` 摘要；`customization` 统计会出现在 install/upgrade/update 结果中。

详见 [development/releases/v0.11-update-layers.md](development/releases/v0.11-update-layers.md)。

在 demo 上的需求开发、更新冲突和 core drift 验证见 [development/validation/v0.11-demo-validation.md](development/validation/v0.11-demo-validation.md)。
自举验证（用本仓库自己的 Harness 管理自身升级、bugfix、gates 与验收）见 [development/validation/v0.11-selfhost-validation.md](development/validation/v0.11-selfhost-validation.md)。

## 0.10.0 本地预览：/harness-update 安全更新入口

- 新增 `/harness-update`（OpenCode / Claude command，Codex skill）及 `python3 .harness/run.py update [--source PATH] [--dry-run]`。
- 更新编排：解析 source → 调新源 `harness.py upgrade --dry-run` 预检 → 正式升级 → 更新前后校验 `protected_snapshot`。
- 保护 task 状态/验收/交接、memory 条目、analysis/notes.md、logs/events.jsonl 和 project.md 人工补充区；`protected_unchanged` 必须为 true，否则返回 `backup_id`/rollback_hint 且不保存 source。
- 固定槽位：`.harness/update.json`（source + last_update，持久，不覆盖）、`.harness/manifest.json`、`.harness/run.py`、`harness-update` 入口和 runtime 的 `update.py`。
- 不自动 `--replace-modified`，不自动合并冲突；成功后才记住 source。
- v0.10 仅支持本地 source checkout；远程 git/自动下载留后续。

详见 [development/releases/v0.10-harness-update.md](development/releases/v0.10-harness-update.md)。

## 0.9.0 本地预览：日志轮转/归档（v1.0.1 起纯文本）

- `logs archive [--dry-run] [--task <id>] [--run <run-id>]`：把旧 run 日志原样移到 `.harness/logs/archive/<task>/<run-id>/`（纯文本，不压缩）；原 run 目录保留 `check.json` + `archived.json` 归档桩。
- 永远保护 `last_check.id` 与最新/`keep_latest_runs` 内 run；旧日志可追溯、`task.json.runs` 和验收状态不变。
- `events.jsonl` 超过 `max_events_mb` 时切成普通 `.jsonl` 文件（不压缩）；archive index 记录 sha256/清单。
- 配置 `.harness/config.json` 的 `logging.retention`：`enabled / keep_latest_runs / archive_after_days / max_runs_per_task / max_total_mb / max_events_mb / archive_dir`（有默认值；旧 `compress_after_days` / `keep_days` 仍可读取）。
- `check` 结束会自动尝试归档（`enabled=true` 时）；不改变 check 结果；`logs summary` 增加 `archived_run_count`，`logs show` 返回归档桩/文件列表。
- 未实现：`logs prune`、archived events 查询、失败 run 更长保留、archive 写后完整性复验。

## 0.8.0 本地预览：任务进度自动分析

- 每次任务状态写入自动更新 `.harness/tasks/<id>/progress.auto.json`：状态、最近 check、`check_is_current`、子任务 collected 数、阻塞、下一步、`state` 和 `next_actions`。
- `task progress <id>` 返回手工 checkpoint、自动 `derived` 和 handoff 列表；`task progress` 会按当前代码实时计算 `check_is_current`，不写文件。
- 任务创建/claim/checkpoint/handoff/delegate/collect/accept/check/loop/finish 及 upgrade 都会刷新自动进度；对老任务也生效。
- 自动进度是 `task.json` 的投影，不是验证证据；`progress.auto.json` 不参与 `evidence_fingerprint`。
- 它是“任务状态变化时刷新”的；若只改源码没触发任何 task 命令，文件 `as_of` 会保留上次时间。要看实时真伪，使用 `task progress`（会比对当前指纹）。
- 日志轮转在 v0.9.0 实现，见 [development/releases/v0.9-log-rotation.md](development/releases/v0.9-log-rotation.md)。

## 0.7.0 本地预览：先不内置 skill / MCP

- **不再内置 skill**：`init` 不再安装 `.opencode/skills/harness-*/SKILL.md`，不生成 `.harness/skills/index.json`。
- **不再内置 MCP**：删除 `harnesskit/mcp_server.py` 与 `mcp-server` CLI，不生成 `.harness/mcp/index.json` 或 `.opencode/opencode.jsonc`。
- 从 v0.4–v0.6 升级会移除旧的内置 skill 文件、MCP 注册表、生成的 opencode MCP 配置与旧 runtime 的 mcp_server.py；用户自写的 skill / 自定义配置不会动。
- v0.3 原有任务入口（OpenCode `/harness-*` commands 与 subagent agents、Codex `.agents/skills/harness-*`）保留；它们不是本版移除的“内置 skill”。
- 项目记忆、`logs` 查看/自动脱敏、任务交接等能力继续保留，仍可直接用 CLI。
- 修复 `analyze --refresh` 后 `project.md` 摘要仍显示旧 `input_digest`：现在自动摘要会刷新、人工补充区保留，`doctor` 也会提示摘要过期。
- 下方 v0.4–v0.6 段落里有关内置 skill/MCP 的描述是历史记录，v0.7 起不再安装。

## 0.6.0 本地预览：日志安全默认 + 一键查看

- gate 日志、`worker.txt`、`prompt.md`、`check.json` / `worker.json` 在写入时**自动脱敏**，常见 token / password / private key / URL 密码改写成 `[REDACTED:KIND]`；原文不另存到备份。
- 新增 `logs summary / show / audit / sanitize`：一条命令看最近检查；旧日志可 `logs sanitize`，升级安装时也会自动脱敏旧 run 日志（不带明文备份）。
- `doctor` 新增 `logs` 审计统计与疑似敏感值 warning；MCP 新增只读 `harness_logs_summary`。
- 新增 `.harness/.gitignore` 默认忽略 `backups/` 和 `.lock/`（避免把未脱敏的本地快照提交）。
- 脱敏是**尽力而为的安全网**，不是绝对保证；使用教程见 [development/releases/v0.6-logs.md](development/releases/v0.6-logs.md)。

## 0.5.0 本地预览：跨人交接（原项目记忆已在 v1.0.1 移除）

- `memory add / list / search / show / approve / supersede / stale`：记忆有 `candidate → active` 生命周期，检索默认只取 active；正文在 `.harness/memory/{lessons,decisions}/`，状态在 `index.json`。
- `memory` 不是 `analysis` 事实表：用于带证据的决策和教训；有 `source_task` / `tags` / `paths` / `confidence` 等字段。
- `task claim / checkpoint / handoff / progress`：新增 `progress.json` + 只追加的 `handoffs/H-*.md`，记录 `done / verified / not_done / blockers / next_steps`、`owner`、branch/commit。
- 历史（v0.7 已移除）：新增内置 skill `harness-memory`（共 7 个）；MCP 新增只读 `harness_memory_search`、`harness_memory_get`、`harness_task_progress_get`。
- `doctor` 新增 `memory` 统计与 candidate/stale 警告；`task_count`。
- `progress.json`/`handoffs/` 不计入 `evidence_fingerprint`；checkpoint 不会让已有 check 证据失效，也不会伪装成 `checks_passed`。
- 没有 embedding/语义搜索：当前 `memory search` 是标准库关键词匹配（title/tag/path/body）。

详见 [development/releases/v0.5-memory.md](development/releases/v0.5-memory.md)。

## 0.4.0 本地预览：项目感知 Harness 壳（全部为加法）

`init` 之后不再只复制通用模板：新增项目分析、机器可读索引、记忆/日志骨架与内置能力。

- `analyze [--refresh] [--dry-run]`：只读扫描当前项目（不执行项目命令、不安装依赖），生成
  `.harness/profile.json` 与 `.harness/analysis/{overview,architecture,conventions,quality,ownership,risks,glossary}.md`。
  自动识别 package.json 的技术栈/脚本/gates，并给出 gaps（无测试、无 git、gates 未实测）和 risks（会 `--fix` 的脚本不入选 gate）。
- 保留原结构：`CONTRACT.md`、`project.md`、`config.json`、`roles/*.md`、`workflows/*.md`、`tasks/<id>/...`、`tasks/<id>/runs/...` 都还在原路径。
- 新增加法：`roles/index.json`、`workflows/index.json`、`tasks/index.json`、`logs/events.jsonl`、`memory/`、
  `prompts/`、`skills/index.json`、`mcp/index.json`、`extensions/`、`wiki/`。
- `task new` 新增 `--depends-on / --priority / --tag`；`task next` 按依赖/状态/优先级推荐；`task delegate --review-required`
  要求独立 `review.md`，`task review` 记录审查；`task collect` 在要求审查时会校验。
- 历史（v0.7 已移除）：仅 opencode 模式会安装内置 skill 到 `.opencode/skills/harness-*/SKILL.md`（v0.5 为 7 个）；并新增
  `.opencode/opencode.jsonc`，注册内置 `harness` 本地 stdio MCP server（`run.py mcp-server`，只读工具）。
- 不会移动现有 `tasks/<id>/runs`；`logs/events.jsonl` 只追加跨任务事件。

详见 [development/releases/v0.4-preview.md](development/releases/v0.4-preview.md)。

## 1. 给存量项目快速建立能力

在业务项目目录中，一键安装 [HAOFUYANG/starlink-harness](https://github.com/HAOFUYANG/starlink-harness) 的固定版本：

```bash
curl -fsSL https://raw.githubusercontent.com/HAOFUYANG/starlink-harness/v1.0.1/install.sh | sh
```

脚本默认获取固定版本，自动执行 init 或 upgrade，安装项目规则、四类命令/技能和独立运行时；无需 sudo 或 pip。需要 Python 3.10+ 和 Git。安装源已预设为远程仓库，也可通过 `--repo` 显式选择其他 Git 仓库。

支持 `--version 0.3.1`、`--ref <commit>`、`--project DIR`、`--tools codex,claude` 与 `--dry-run`；项目 status 可查看来源仓库、ref 和实际 commit。完整参数及发布步骤见 [一键安装说明](docs/installation.md)。

已下载源码时，在本仓库执行，目标可以是已有 Git 项目，也可以是普通目录：

```bash
# 先查看将写入哪些文件，不修改项目
python3 harness.py --project /path/to/project init --dry-run

# 一次接入全部工具；也可 --tools codex claude 按需选择
python3 harness.py --project /path/to/project init
```

安装只新增 `.harness/` 和选定工具的入口。已有 `AGENTS.md`、`CLAUDE.md` 保留原有文本，追加受管标记区块；同名角色文件或受管区块存在冲突时，整个操作会在写入前停止。不会自动安装 AI CLI、猜测项目测试命令或修改工具权限。

init 完成后，进入目标项目重新启动 CLI 会话，即可用安装的入口开始任务：

| 任务 | Claude Code / OpenCode | Codex |
| --- | --- | --- |
| 快速研发 | `/harness-quick 给列表增加搜索` | `$harness-quick 给列表增加搜索` |
| 复杂场景 | `/harness-complex 重构订单状态机` | `$harness-complex 重构订单状态机` |
| Bug 修复 | `/harness-bugfix 修复重复扣款` | `$harness-bugfix 修复重复扣款` |
| 产品调研 | `/harness-research 调研知识库产品` | `$harness-research 调研知识库产品` |
| Starlink 代码研发 | `/starlink-task 给订单接口增加幂等控制` | `$starlink-task 给订单接口增加幂等控制` |

**Starlink 代码研发**是通用的前端 / 后端 / 全栈代码开发流程，默认角色为
`lead → developer → qa → reviewer`。`developer` 会在 `task context` 中读到
`.harness/skills/starlink-task/SKILL.md`，并读取步骤中的 `uses: skill:starlink-task` 声明；
宿主支持且获授权时才调用原生 skill，否则按该文档执行并如实记录。流程要求
`implementation` / `verification` 证据和独立审查。
历史任务不默认读取；有 `depends_on`、文件 / 接口重叠或重复故障时，先 `task list`，再读相关任务的 `delivery.md`、`context.md` 和最近通过的 `check`。

这些指令输入到 **Agent 会话**，不是系统 shell。Agent 会创建任务并立即执行工作流，无需提前手工 task new；用户没有提供任务目标时会先询问目标。已有任务可在描述中明确“继续任务 ID”。命令是指令模板，执行仍遵循当前工具授权；检查通过后由负责人确认业务验收。

Claude Code 使用 `.claude/commands/harness-*.md`，OpenCode 使用 `.opencode/commands/harness-*.md`；`starlink-task` 使用同名的 `.claude/commands/starlink-task.md` / `.opencode/commands/starlink-task.md`。Codex 使用 `.agents/skills/harness-*/SKILL.md`，`starlink-task` 使用 `.agents/skills/starlink-task/SKILL.md`，以 `$技能名` 或技能选择器调用，不承诺 `/harness-*` 语法；已弃用的用户级 `/prompts:*` 不在 init 范围。TRAE 保持显式 Rules 接入，不生成未经验证的命令注册文件。

已初始化的 0.1.0 项目执行新版 `harness.py --project /path/to/project upgrade` 即可补装入口；不要用项目中的旧 runtime 期待获取新版本。`doctor` 的 task_entrypoints 会列出具体命令与安装状态。入口文件与角色文件一样受哈希检测、冲突保护和备份恢复管理。

也可以用脚本显式创建任务。在**目标项目**中运行：

```bash
python3 .harness/run.py status
python3 .harness/run.py doctor
python3 .harness/run.py task new quick "为列表增加筛选" --id filter \
  --accept "筛选结果符合输入条件，清空后恢复全部结果"
```

不指定 `--id` 时，任务 ID 会自动生成成 `20261220-quick-为列表增加筛选-7f3a` 这种可读格式；也仍可显式使用 `--id filter`。旧任务目录保留原名，不会自动迁移。

把这段话交给当前 coding agent：

> 读取 `.harness/CONTRACT.md`、`.harness/project.md` 和 `.harness/tasks/filter/brief.md`，调查项目现状，完成任务并验证。按需使用角色协助，将发现和续接信息写入 context.md。交付前运行质量门禁并核验验收标准。

首次接入请填写 `.harness/project.md`，在 `.harness/config.json` 配置项目真实的测试、lint、构建命令。缺少门禁时，工具会拒绝将检查判为通过。

也支持安装为命令：`python3 -m pip install /path/to/starlink-harness`，随后使用 `starlink-harness --project /path/to/project status`。无需 pip 时，始终可用 `python3 /path/to/starlink-harness/harness.py ...`。

## 2. 工具适配与角色协作

| 工具 | 安装的入口 | 子 Agent 使用方式 |
| --- | --- | --- |
| Claude Code | `CLAUDE.md`、`.claude/commands/harness-*.md`、`.claude/agents/harness-*.md` | 工具加载项目级自定义 subagent，主会话按交接文件分派 |
| Codex | `AGENTS.md`、`.agents/skills/harness-*/SKILL.md` | 通用角色 + handoff；当前运行环境支持并获授权时可由主 Agent 原生分派，否则独立会话或串行执行 |
| OpenCode | `AGENTS.md`、`.opencode/commands/harness-*.md`、`.opencode/agents/harness-*.md` | 项目级 `mode: subagent`；例如 `@harness-qa` |
| TRAE | `.harness/adapters/trae.md` | 在 IDE 项目 Rules 显式加入规则；自定义 Agent、独立会话或串行执行 |

十种角色：研发负责人、产品经理、调研、架构、前端、后端、开发工程师、测试、代码审查、交付运维。

本工具建立角色契约和交接记录；`delegate` **只生成交接，不启动 Agent 进程**。原生子 Agent 的可用性、权限、模型和并行能力由具体工具版本及会话环境决定。TRAE 的规则路径没有在本工具中做自动加载保证。

```bash
python3 .harness/run.py task delegate filter frontend "实现筛选交互" --scope "src/components/Filter.tsx"
# 输出子任务 ID，例如 01-frontend-实现筛选交互-7f3a
python3 .harness/run.py task delegate filter qa "验证筛选" \
  --scope "tests/filter，其他目录只读" --depends-on 01-frontend-实现筛选交互-7f3a
```

将生成的 `subtasks/<id>/handoff.md` 交给对应 Agent。主 Agent 检查非空 `result.md` 后执行：

```bash
python3 .harness/run.py task collect filter 01-frontend-实现筛选交互-7f3a
```

先收集依赖，再收集后续任务。实现角色在不同 worktree 或不重叠目录中工作，主 Agent 负责合并、审查和最终交付。范围与只读约束是协作约定，不能代替工具自身的权限隔离。

## 3. 五种任务入口

| 类型 | 场景 | 工作流重点 |
| --- | --- | --- |
| `quick` | 小功能、快速启动 | 最小目标 → 实现 → 相关检查 → 交付 |
| `complex` | 跨模块、长周期、复杂场景 | 需求 → 架构/计划 → 依赖拆解 → 阶段集成 → 审查/回滚 |
| `bugfix` | Bug 修复、回归处理 | 复现 → 根因 → 最小修复 → 回归验证 |
| `research` | 产品、竞品、技术调研 | 决策问题 → 一手来源 → 事实/推断 → 对比与建议 |
| `starlink-task` | 前端 / 后端 / 全栈代码研发 | 对齐边界 → 读 workflow skill → 实现 → 验证 → 独立审查 |

```bash
python3 .harness/run.py task new complex "重构订单状态机" --id orders --accept "历史订单保持兼容"
python3 .harness/run.py task new bugfix "修复重复扣款" --id payment --accept "重复请求只扣款一次"
python3 .harness/run.py task new research "调研知识库产品" --id kb --accept "提供带日期与来源的比较和建议"
python3 .harness/run.py task list
python3 .harness/run.py task show orders
```

每个任务持久化 `brief.md`、`plan.md`、`context.md`、`task.json`、子任务结果和运行日志。换工具或会话后读取同一目录即可继续。调研任务也需要为交付物配置可执行检查；来源真实性、建议质量仍由负责人核验。

## 4. 质量门禁与 Loop

编辑目标项目 `.harness/config.json`，每条命令使用 **argv 数组**，工作目录固定为项目根目录：

```json
{
  "schema_version": 1,
  "gates": [
    {"name": "test", "argv": ["npm", "test", "--", "--run"], "timeout_seconds": 180},
    {"name": "build", "argv": ["npm", "run", "build"], "timeout_seconds": 180}
  ],
  "loop": {"max_rounds": 5, "timeout_seconds": 300, "stagnation_rounds": 2}
}
```

以上 npm 命令只是格式示例，必须替换为项目已验证的命令。Windows 上按实际执行文件使用 `npm.cmd` 或 `python`；需要 shell 内建命令时必须显式指定 shell argv，自行承担其命令解释行为。

手动验证与交付：

```bash
python3 .harness/run.py check filter
# 人工核验业务验收、交付物及子任务结果后：
python3 .harness/run.py task finish filter --summary "筛选交互已完成；相关测试和构建通过，已核验清空及空结果行为"
```

循环模式接受任意兼容 worker，提示词通过 stdin 传入，同时支持 `{prompt}` 绝对文件路径和 `{task}` ID 占位符：

```bash
python3 .harness/run.py loop filter \
  --worker '["python3", "scripts/agent_worker.py", "{prompt}"]' \
  --rounds 5 --timeout 300
```

如果工具已安装、登录并配置好权限，可以直接传入它的命令，无需桥接脚本：

```bash
# Codex：显式使用 workspace-write；不关闭沙箱或绕过权限规则
python3 .harness/run.py loop filter --worker '["codex", "exec", "--sandbox", "workspace-write", "-"]'
# Claude Code：读取 stdin；沿用当前工具的授权策略
python3 .harness/run.py loop filter --worker '["claude", "-p"]'
# OpenCode：指示它读取本轮提示词文件
python3 .harness/run.py loop filter --worker '["opencode", "run", "读取 {prompt}，按其中工程任务完成一轮工作"]'
```

命令格式依据 [Codex 非交互模式](https://learn.chatgpt.com/docs/non-interactive-mode)、[Claude Code 非交互模式](https://code.claude.com/docs/en/headless) 和 [OpenCode CLI](https://opencode.ai/docs/cli/)。请用已安装版本的帮助核对支持情况；本仓库测试不实际调用付费模型。需要定制模型、远程执行或结果转换时，才使用项目自己的 `agent_worker.py` 桥接脚本。工具未获得所需权限时应先按工具流程配置授权，本工具不添加跳过审批参数。接口和不调用模型的可运行示例见 [Loop 使用说明](docs/loop.md)。

每轮执行 `worker → 全部门禁 → 记录证据 → 反馈下轮`。检查通过后状态为 `checks_passed`，仍需 `task finish` 确认业务验收。失败会按 worker 失败/超时、停滞或轮数耗尽停止，状态为 `blocked`；修复条件后可再次运行。

## 5. 版本识别、升级与恢复

```bash
# 已安装到目标项目的版本与受管文件状态
python3 .harness/run.py status

# 使用新版本工具升级；项目中的旧 runtime 不会自行下载新版本
python3 /path/to/new-kit/harness.py --project /path/to/project upgrade --dry-run
python3 /path/to/new-kit/harness.py --project /path/to/project upgrade

# 一次识别多个指定项目
python3 harness.py scan /path/to/project-a /path/to/project-b

# 如确实需要覆盖本地受管内容，显式选择，并记录输出 backup_id
python3 harness.py --project /path/to/project upgrade --replace-modified
python3 .harness/run.py restore BACKUP_ID
```

- `.harness/manifest.json` 记录 `kit_version`、`schema_version`、工具列表及每个受管内容的 SHA-256；一键安装额外记录 source.repository/ref/commit。
- `status` 同时展示运行 CLI 的版本和项目应用版本；缺失/修改文件会报告 drift，并返回非零退出码。
- `task.json` 记录创建时的 kit 版本，任务升级后仍保留来源版本。
- 原有规则标记以外的改动、`project.md`、`config.json`、任务和证据由项目维护，升级保留。
- 受管内容发生本地修改时默认拒绝升级；自定义角色建议放在团队自有文件中再从上下文引用。
- 安装和升级先保存 `.harness/backups/<id>.json`，恢复前检查文件是否有后续变化；恢复本身也创建可撤销备份。
- 禁止降级；未知 schema 直接拒绝。当前只支持 schema 1，不声称支持尚未定义的迁移。
- 同版本升级幂等；不自动移除已安装的适配器。详见 [版本与发布规范](docs/versioning.md)。

## 项目内结构

```text
AGENTS.md / CLAUDE.md             按需追加的工具入口
.claude/agents/harness-*.md       Claude 角色适配（按需）
.opencode/agents/harness-*.md     OpenCode 角色适配（按需）
.claude/commands/harness-*.md     Claude Code 斜杠命令（按需）
.opencode/commands/harness-*.md   OpenCode 斜杠命令（按需）
.agents/skills/harness-*/SKILL.md Codex 项目级技能（按需）
.harness/
  manifest.json                  项目应用版本及受管哈希
  run.py + runtime/              随项目携带的独立运行时
  CONTRACT.md                    通用工程契约
  project.md + config.json       团队维护的上下文与门禁
  roles/ + workflows/            角色与场景协议
  standards/                    纯 Markdown 规范包（只含 .md；路由在 runtime 的 standards_catalog.json）
  adapters/trae.md               TRAE 显式接入说明（按需）
  tasks/<id>/                    任务、上下文、交接、证据和交付
  backups/                       安装/升级变更前快照
```

建议把入口、manifest、runtime、角色、工作流和团队配置提交到业务项目 Git。任务与运行日志按团队敏感信息政策管理；备份含原文件内容，不应无审查公开发布。检查 SHA-256 是完整性/修改检测，不是供应链签名或对抗恶意 Agent 的安全边界。

## 开发资料与迭代

- [开发日志索引](development/README.md)
- [开发历史 HISTORY](development/HISTORY.md)
- [关键设计决策 DECISIONS](development/DECISIONS.md)
- [待办 TODO](development/TODO.md)
- [原始设计资料归档](development/archive/README.md)
- [标准包与上下文使用](docs/standards.md)
- [Context Pack 文件覆盖](docs/context.md)
- [企业级规范包](standards/enterprise-harness/INDEX.md)（已安装并接入 `context_policy` / `task context`）
- [HTML 工程报告](harness-report.html)

## 本仓库验证

```bash
sh -n install.sh
python3 -m unittest discover -s tests -v
python3 harness.py --help
```

CI 配置了 Linux、macOS、Windows × Python 3.10/3.12/3.13 的矩阵；本地验证结果不能替代尚未运行的 CI。实现架构和边界见 [工程设计](development/design.md)，适配依据见 [官方资料](development/adapters.md)。
