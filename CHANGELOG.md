# 更新记录

## 1.7.0 — 2026-12-26

### 执行问题修复

- 命令文本、workflow 与 `CONTRACT.md` 明确区分“方案确认”（`plan_approval.confirmed_by`）与“业务验收确认”（`finish --confirmed-by`），非交互运行最终交付一律填写 `auto:<模型>`。
- 明确实现后直接运行 `check` 并以其 run 为唯一交付证据，不要先手动重复运行同一组 gate；`check` 的失败日志用于定位修复。
- 非交互运行禁止调用 `question` 等交互提问工具；quick 需要提问、complex 需要确认时直接把问题/方案作为回复输出并结束本轮。
- 标准包技术栈降级改为文档级：通用设计/需求/数据/质量规范始终保留在 `must_read`，仅 `java-coding-standard.md` 这类声明 `stack` 的文档在项目技术栈不匹配时降级到 `optional_read`（带 `downgraded: true` 与 `stack_mismatch`）；修正 `stack_mismatch.project` 混入 `package_manager` 等 runtime 键值的问题。
- `update --source` 默认不把本地绝对路径写入 `.harness/update.json` 与 `last_update.source`；新增 `--save-source` 显式选择持久化以便复用。
- `task context` 的 `steps[]` 新增 `number`（workflow 原始序号）与 `display`（`N. [mode] title`），按角色过滤后仍保留原始编号。
- quick 命令提示：需求改变对外响应字段或接口时，将是否同步 README/协议示例写入验收标准或交付说明；文档补充 npm 版本跳过 1.4.1/1.5.0 的说明。
- 新增 `tests/test_v20_fixes.py` 3 项与更新 `tests/test_update.py` 测试；全量 **165 Python tests OK**，TUI **8 pass**。

## 1.6.0 — 2026-12-26

### 标准包清理与模式标注

- 清理内置 `enterprise-harness` 规范包中 8 份过度定制化文档：`conceptual-design-standard.md`、`architecture-standard.md`、`tech-stack-standard.md`、`api-design-standard.md`、`ui-design-standard.md`、`ui-structure-reference.md`、`unit-test-standard.md`、`project-init-standard.md`；保留通用需求、设计、数据、质量与 Java/Spring 编码规范，并同步更新索引、来源记录、`standards_catalog.json` 与 `docs/standards.md`。
- 通用化 `general-principles-standard.md`，移除对企业概设模板、批次与已删除文档的依赖。
- workflow 新增 `mode` 字段（quick / complex / research）；`workflow_text`、brief.md、`.opencode/commands/*.md` 与 `task context` 的步骤序号后统一标注 `[quick]` / `[complex]` / `[research]`，任务上下文 `workflow` 与每个 `step` 均返回 `mode`。
- 新增 `tests/test_v19_standards_mode.py` 3 项测试；全量 161 个 Python 测试与 8 个 Node 测试通过。

## 1.5.0 — 2026-12-26

### 开发流程：quick 自主开发与 complex 方案确认

- `starlink-task-quick` 明确自主开发策略：需求与约束明确时，形成实现方案后可直接自主开发，无需等待用户确认；只有遇到需求不明确、约束冲突、方案取舍或高风险不确定项时才向用户提问（同步更新 workflow、命令文本与 `CONTRACT.md`）。
- `starlink-task-complex` 新增 `plan-confirm` 步骤及 `plan_approval` 硬校验：实现前必须完成 `plan.md` 并向用户展示方案，取得明确确认后通过新命令 `task approve-plan <id> --confirmed-by <确认人/来源> [--summary ...]` 记录；未确认、`plan.md` 仍为空/模板或方案变更导致确认失效时，`check` / `loop` 拒绝执行。非交互运行无法取得确认时必须停在方案阶段并报告等待确认，不得伪造确认。
- `task context` 与 `progress.auto.json` 新增 `plan_approval`（`required/plan_ready/approved/stale/confirmed_by/summary/at`）；未确认时进度状态为 `needs_plan_approval` 并给出下一步提示；记录 `task.plan_approved` 事件。
- workflow schema 新增可选布尔字段 `plan_approval`（默认 `false`），内置 complex 设为 `true`；custom workflow 可复用同一确认机制。
- 新增 `tests/test_v18_plan_approval.py` 8 项测试；全量 158 个 Python 测试与 8 个 Node 测试通过。

## 1.4.1 — 2026-12-26

### 发布与安装修复

- 补齐 1.4.0 的源码提交与 `v1.4.0` tag，并同步文档中的版本引用与 GitHub 安装链接；1.4.0 发布时源码仍停留在 1.3.0 且缺少 tag，导致 `v1.4.0` 安装地址不可用。
- `starlink-harness upgrade` / `/harness-update` 输出新增 `ok`、`project_version`、`from_version`、`to_version`，与 `update` 输出和 `/harness-update` 指引一致。
- 安装与发布文档补充 npm 12 默认拦截 `postinstall`（需 `--allow-scripts=starlink-harness` 或手动执行 `install-opencode-command` / `install-opencode-tui`）以及 npm 缓存导致 `@latest` 短暂解析旧版本的说明；发布步骤补充 staged publish / approve 流程。

### 诊断与指纹修复

- `profile` 的 `input_digest` 收窄为“文件清单 + manifest/config 内容”，普通源码编辑不再使 profile 判定过期，`doctor` 不再在每次开发改动后误报“profile 可能已过期”。
- `evidence_fingerprint` 忽略 `.harness/project.md` 中自动生成的 `input_digest` 快照行（人工补充区仍计入），`analyze --refresh` 不会让已通过 check 的 `finish` 失效。
- `doctor` 在任务 `runs/*/check.json` 中已有覆盖当前 gates 的通过记录时隐藏 `gates-unverified` 静态 gap；未运行过 check 的项目仍会提示。
- 新增 `tests/test_v17_fixes.py`；全量 150 个 Python 测试与 8 个 Node 测试通过。

## 1.4.0 — 2026-12-26

### OpenCode 实测修复

- 分支识别优先直接读取 `.git/HEAD`（支持普通仓库、worktree/submodule 的 `gitdir:` 文件），不再依赖 git 子进程；在 Python 架构或 git 环境异常时不会再静默退化为 `default`，`git symbolic-ref` 仅作回退。
- 项目锁 `.harness/.lock` 增加最长 5 秒的短暂等待，适配 Agent 并行发出的多个命令；超时错误包含当前持有者 `pid/time` 并提示“稍后重试，仅在确认进程退出后才删除锁”。
- `evidence_fingerprint` 不再包含任务记录文档 `context.md`：`check` 通过后继续在 `context.md` 记笔记/审查结论不会让 `finish` 报“请重新 check”；源码、配置、`plan.md` 与验收标准变化仍会使 check 失效。
- `task finish` 新增 `--confirmed-by <确认人/来源>`，写入 `task.json.confirmed_by` 与 `delivery.md` 的“确认人”行；命令与契约要求在非交互运行无法取得人工确认时如实填写 `auto:<模型>`，不得伪造人工确认。
- `task context` 不再把独立的 workflow prompt 列为 `must_read`（步骤与上下文策略已内嵌在 `brief.md`）：quick 的 must_read 从 4 项 3.6k 字符降至 3 项约 2.5k，complex 少读约 1.7k 字符；workflow prompt 移入 `optional_read`。
- 标准包路由读取 `.harness/profile.json` 的技术栈：项目栈与标准包 `stack` 声明（如 Java/Spring/Vue）不匹配时，该包 `must_read` 降级为 `optional_read` 并标 `downgraded: true`、`packs[].stack_mismatch`；profile 缺失或为空时不降级。
- `AGENTS.md` 受管块与 `CONTRACT.md` 新增兜底：消息以未展开的 `/starlink-task-*`、`/harness-*`、`/starlink-init` 开头时先读取 `.opencode/commands/<name>.md` 并严格执行 `task new` → `task context` → `check` → `finish`；README 补充 `opencode run` 不展开 slash command 的说明。
- `.harness/.gitignore` 增加 `__pycache__/`、`*.pyc`（升级时对已有 .gitignore 追加缺失条目）；生成的 `.harness/run.py` 与 `harness.py` 设置 `sys.dont_write_bytecode = True`，运行时不再在业务项目中产生 `.pyc`。

### 多生态验证识别与门禁选择

- 多生态验证识别：除 Node 外新增 Java（Maven/Gradle wrapper、checkstyle/spotless/failsafe 插件、有测试源码才生成 test）与 Python（uv/poetry/.venv/python3 运行器、compileall、ruff/format、mypy/pyright、pytest/unittest 回退）候选门禁；profile 新增 `project_type`、`ecosystems`、`verification_notes`，候选与配置 gate 新增 `stage`（默认 `generic` 兼容旧配置）、`cwd`、`produces` 与分层默认超时。探测只读文件、不执行项目命令，兼容 Python 3.10（不依赖 `tomllib`）。
- 前端/Node 后端区分：前端项目只生成 `typecheck`/`lint`/`style`/`format` 静态检查门禁，暂不生成单测/E2E（已有 test 脚本只记录 note）；Node 后端按 scripts 探测 typecheck/lint/style/format/test/integration/e2e（e2e 需 playwright/cypress），排除 `--fix`/`--write`/`--watch`，裸 vitest 自动补 `--run`；`build` 从自动候选中移除。
- `build` 在所有内置工作流中都不运行：`select_gates` 统一跳过 `stage: build` 并写入 `check.json.skipped_gates`；全部 gate 被跳过时 `check`/`loop` 明确报错（不真空通过），除非 config 显式设置 `"gates_policy": {"allow_empty": true}`（`check.json.no_gates_acknowledged`）。quick 与 complex 运行同一组项目识别出的非 build gate；`context_policy.check_stages` 作为可选扩展（非空、不能含 build），内置 workflow 不设置。
- `task context` 新增 `verification`（本次将运行/跳过的 gate、stage、cwd、超时、命令可用性、notes）；新增 `check --dry-run`；`check.json` 记录 `workflow`、`stage`/`cwd`、`skipped_gates` 与不可用标记 `unavailable`/`error`；`delivery.md` 写明已运行/已跳过的验证范围；`check` 对缺少依赖的命令给出明确提示而非误导为代码失败。
- 门禁执行与指纹：gate 支持 `cwd`（项目内相对目录）、`produces`（额外指纹忽略路径）；子进程默认注入 `PYTHONDONTWRITEBYTECODE=1`、`NO_COLOR=1`、`CI=1`；指纹忽略 `.pytest_cache`/`.mypy_cache`/`.ruff_cache`/`.hypothesis`/`coverage`/`htmlcov`/`target`/`.gradle`/`out`/`.nuxt`/`.svelte-kit`/`.coverage*` 等运行产物，避免门禁自身产物触发 `source_unchanged=false`。
- 升级迁移与诊断：`config.gates` 仍等于旧版自动候选时自动替换为新候选（去掉 build、补全 stage/cwd）；用户修改过的配置保持不变，`doctor` 提示旧 build 门禁并新增 `gate_plan`/`verification`/命令可用性检查；新增 `upgrade --refresh-gates` 显式重建候选。CONTRACT/命令文本明确 Agent 不得为通过 check 擅自增删改 gate 配置。
- 新增 `tests/test_v15_fixes.py` 与 `tests/test_v16_verification.py` 覆盖以上行为；全量 143 个 Python 测试与 8 个 Node 测试通过。

## 1.3.0 — 2026-12-26

版本号 1.1.0 / 1.2.0 已被历史开发标签占用，本版使用 1.3.0。本版包含破坏性调整：工具支持收缩为仅 OpenCode，移除子任务 / 子 Agent 机制与旧编码 workflow ID；
升级会先备份，安全清理未修改且停用的旧受管文件，并保留任务、配置、自定义定义、人工备注和项目自有文件。

- 编码工作流合并重设计：移除 `quick` / `complex` / `bugfix` / `starlink-task` 新任务入口，只保留 `starlink-task-quick`（scope → implement → verify-deliver，最小按需，不要求 plan / 证据 / 独立 review，可 `task reclassify` 升级）、`starlink-task-complex`（7 步绑定角色，要求 `requirements` / `architecture` / `risks` / `verification` 证据与独立审查）和 `research`；旧任务通过 `workflow.legacy_from` 兼容读取与 finish。
- 上下文三级阅读：`context_policy` 新增 `reference_reads` 与 `contract_read`；`task context` 返回当前角色参与的 `steps` 与精简后的 `must_read` / `optional_read`（省略 `--role` 默认 `lead`）；`starlink-task-quick` 不注入标准包，`starlink-task-complex` 按 workflow / role 路由纯 Markdown 标准包。
- 移除子任务 / 子 Agent 机制：删除 `task delegate` / `task collect` / `task review`、`subtask` 状态与 finish 校验、`subagent_policy`、agent 适配文件及 progress / TUI 中的子任务与 review 展示；旧任务中的 `subtasks` 字段可读取但忽略。
- 仅保留 OpenCode：移除 Claude、Codex、TRAE 的命令 / 技能 / Agent / 规则适配（`.claude/`、`.agents/skills/`、`CLAUDE.md` 受管块、`.harness/adapters/trae.md`）；升级只清理未修改的旧受管文件，修改过的内容保留，并剥离未修改的 `CLAUDE.md` 受管块；`install.sh` 与 `--tools` 只接受 `opencode`。
- 任务目录按当前 Git 分支组织：自动任务 ID 为 `<分支>/<序号>-<UTC时间>-<标题简称>`（如 `feat/login/01-20261226T101500-修复登录跳转`），同一分支内序号递增，无 Git / detached HEAD 回退 `default`；索引、日志、进度与 TUI 支持嵌套任务目录，旧任务目录与显式 `--id` 兼容。
- 清理冗余生成物：不再生成 `.harness/prompts/`、说明性 README、`roles/index.json` 与内置 complex skill；`workflows/index.json` 精简为 TUI 摘要。升级按旧 manifest 与内容哈希清理未修改旧文件，保留 `.harness/custom/`、用户自建文件、旧 `analysis/notes.md` 人工备注，且尊重显式 `config.gates: []`。
- npm 升级链路与存量保护加固：`starlink-harness upgrade` 与 `/harness-update` 都校验 `protected_unchanged` 并返回备份/回滚提示；`/harness-update` 可优先使用本机全局 npm CLI 升级；补充 npm 已有项目升级文档与发布步骤，统一包内文件权限，版本一致性测试覆盖 `package.json`；全量 105 Python + 8 Node tests 通过。

## 1.0.1 — 2026-12-20（正式版）

本版整合 v1.0.0 之后的全部改动（开发阶段曾用 1.1.0 / 1.2.0 编号）：

- 工程目录、GitHub 仓库、Python 项目名与 CLI 主命令统一为 `starlink-harness`；`ai-harness` 保留为兼容别名。
- 新增 npm 全局包 `starlink-harness`：`npm install -g starlink-harness` 的 `postinstall` 写入 OpenCode 全局命令 `/starlink-init`；Node 启动器调用内置 Python 运行时，可为当前项目安装 `.harness` 与 OpenCode 入口。
- 同一 `starlink-harness` npm 包新增只读 Harness TUI 状态侧边栏和 `/harness-status`：展示未完成任务、check 是否过期、待补 evidence、review、子任务和 session context 用量；只读 `.harness` 与宿主 API，不读 sqlite/auth、不运行 git/shell。全局安装把包的绝对安装目录写入 OpenCode `cli.json`（本地 tarball 可直接加载），卸载前用 `starlink-harness uninstall-opencode` 清理全局命令与 TUI 配置。
- workflow 新增 `context_policy`：`quick` 用 minimal-just-in-time，`bugfix` 用 evidence-first，`complex` 用 survey-then-decide。
- workflow prompt、CONTRACT 与角色共享指引先看当前任务 `task context` 和 policy，不再对所有角色统一要求全量读取项目资料。
- 新增 `task context`、`task evidence`、`task reclassify`；`finish` 校验 workflow 的 required_evidence 与 complex 的独立 review 要求。
- loop 只回灌失败 gate 的日志尾部（每个最多 2000 字符，总预算 6000），完整日志仍在 runs 下。
- 可读的自动命名：任务为 `<YYYYMMDD>-<workflow>-<slug>-<4hex>`，run 为 `<3位序号>-<UTC时间>-check-<4hex>`，subtask 为 `<2位序号>-<role>-<slug>-<4hex>`；显式/旧 ID 兼容。
- 日志归档不再生成 `.tar.gz` / `.gz` / `.zip`：旧 run 日志原样复制到 `.harness/logs/archive/<task>/<run-id>/`，events 轮转成普通 `.jsonl`；retention 使用 `archive_after_days`。
- 新增 `tests/test_v11_naming.py`、`tests/test_v12_context.py` 等测试，全量 92 tests 通过；OpenCode 三场景 demo 验证见 [v1.2-demo-validation.md](development/validation/v1.2-demo-validation.md)。
- 新增显式 `--allow-downgrade`：默认仍拒绝降级；当前发布线重置为 1.0.1 时可在确认后备份并同步受管文件。
- 移除未实现的 `.harness/wiki/`、`.harness/extensions/` 默认占位；升级时只清理未被修改过的旧占位文件。
- run 日志文件改用 `.txt` 后缀（`gate-N.txt`、`worker.txt`），不再生成或扫描 `.log`；升级时会把未被占用 `.txt` 的旧 `gate-*.log` / `worker.log` 原名迁移并更新 JSON 路径引用。
- 标准包安装到 `.harness/standards/` 且只包含纯 Markdown（`INDEX.md`、`PROVENANCE.md`、`design-rules/*.md`）；workflow/role 路由移入 runtime 的 `harnesskit/standards_catalog.json`，workflow 的 `context_policy.standard_packs` 选择规范，`task context` 返回 `standards.must_read`。
- 原标准包里的 hooks、gates、HTML 视觉参考、上游 `CLAUDE.md` / `AGENTS.md` / `SKILL.md` 和来源 JSON 移到 `development/standards-reference/`，不随标准包安装。
- 移除 memory 功能：不再生成 `.harness/memory/`，删除 CLI、提示、doctor 统计和保护快照中的 memory 分支；旧空占位会在升级时清理。
- `quick` 入口改为专属精简提示，不再套用 complex 的 delegate/review/证据说明；`plan.md` 在 quick 只作可选阅读，`required_artifacts` 不含 plan；标准只保留设计总纲 + 角色主规范，其余进入 `optional_read`。
- 新增 `starlink-task` 代码研发流程与 `/starlink-task`（Claude / OpenCode）/ `$starlink-task`（Codex）入口：`developer` 读取 `.harness/skills/starlink-task/SKILL.md`，支持前端、后端或全栈开发，并接入 `uses: skill:starlink-task` 声明；历史任务只在依赖、文件重叠或重复故障时定向读取。
- 新增项目自定义标准包：`.harness/custom/standards/<pack-id>/*.md` + `.harness/custom/standards_catalog.json`，自定义 workflow 的 `context_policy.standard_packs` 可引用；`task context` 合并 `origin: custom` 文档；未知包进入 definitions issue / `standards.missing`。
- 补齐上下文覆盖：`optional_read` 增加 README、config、custom README、prompts README、当前任务的 progress / delivery / handoffs。
- 去重：通用规则只由 `.harness/CONTRACT.md` 承担，role / workflow 只保留各自差异；删除 `.harness/prompts/shared/*.md`，不再重复读取。
- 清理 `analysis/`：移除生成主题文档、
  `analysis_topics` / `context_topics` 路由及对应上下文；`analyze` 只生成 `profile.json` 和 `project.md`，doctor 的新鲜度字段改为 `profile`。
- `analyze` 生成的 `profile.json` / `project.md` 现在反映 `.harness/config.json` 实际配置的 gates（新增 `gates_source`、`candidate_gates` 字段）；无 `package.json` 的项目配置 gates 后，profile 不再误报 `no-gates` / `missing-test`。`doctor` 新增 `profile.gates_stale` 提示 profile 与 config 门禁不一致。
- 内置 `quick` / `complex` / `bugfix` / `research` 的步骤也声明 `roles`（与 `starlink-task` 一致）；`task context` 返回当前角色参与的 `steps` 与 `steps_total`，省略 `--role` 时默认 `lead`（该 workflow 无 `lead` 时取首个角色）并自动加载对应角色 prompt。
- `source_fingerprint` 排除 manifest 受管文件（命令 / Agent / 技能 / 角色等）；`AGENTS.md` / `CLAUDE.md` 只计受管标记块之外的项目自有内容。升级 Harness 自身不再让已通过的 check 失效；新增 `tests/test_v13_managed_fingerprint.py` 与角色 / 默认角色回归测试，全量 97 tests 通过。
- 精简 README：保留当前版本的使用说明，v0.4–v1.0.0 的版本说明统一收口到本文件与 `development/`。

## 1.0.0 — 2026-12-20（正式版）

- 首个正式版：整合从 v0.4 到 v0.11 的项目分析、任务协议、角色与工作流、质量门禁、受限循环、项目记忆、交接、日志脱敏/归档、安全更新与恢复。
- 包含文件归属分层（core / default / custom）、`.harness/custom/` 自定义角色与工作流、结构化 step `uses` 引用（仅声明，不自动执行）。
- 兼容 v0.11.0 的文件格式与命令语义；84 个自动化测试通过；自举验证用 Harness 自身完成了升级、bugfix、gates 与交付。
- 包名 `starlink-harness` 与 CLI `ai-harness` 保持不变；工程名与源码目录为 `starlink-harness`。

## 0.11.0 — 2026-12-20（本地预览）

- 引入文件归属分层：manifest 的每个记录新增 `tier: core | default`；core（runtime/run.py）可安全替换，默认内容文件被改仍会冲突保护。
- 新增 `.harness/custom/` 用户定义层：`roles/*.json`、`workflows/*.json` 由 `load_catalog` 合并进 `roles/index.json` / `workflows/index.json`；覆盖内置同名 ID 必须写 `"overrides": "<id>"`，否则作为冲突并在升级前阻止写入。
- 工作流步骤改为结构化 `{id,title,description,uses}`（默认步骤也自动补 id）；`uses` 支持 `skill:foo` / `mcp:foo` / 对象引用，引用类型为开放命名空间，当前只校验声明、不自动执行。
- 新 `roles/index.json` 和 `workflows/index.json` 带 `origin`（builtin/custom）与 `overrides`；自定义角色可通过 `task delegate` 使用，自定义工作流可通过 `task new <id>` 使用。
- install/upgrade 先校验自定义定义（非法 JSON、ID 冲突、未知角色等）；doctor 新增 `definitions` 摘要与问题提醒；分析 topics 的 load_for 会包含自定义角色。
- 新增 `.harness/custom/README.md` 模板说明；更新 README/docs 与 4 个新测试。
- 自举验证发现并修复 doctor 对手工配置 gates 的误报：config.gates 已有时不再提示 no-gates；有测试 gate（按名称/argv 识别）时不再提示 missing-test；新增 `tests/test_v011_selfhosting.py`（总 84）。

## 0.10.0 — 2026-12-19（本地预览）

- 新增 `/harness-update` 命令入口（OpenCode/Claude command、Codex skill）和 `run.py update [--source] [--dry-run]`。
- 新增安全更新编排：新源 upgrade dry-run 预检 → 正式升级 → protected_snapshot 前后对比 → source/last_update 记录。
- 保护 tasks/memory/notes/events/project 人工补充区；失败/受保护内容变化时不保存 source 并返回 backup_id/rollback_hint。
- 新增 `.harness/update.json` 与 `.harness/update/README.md` 固定槽位；doctor 增加 update_commands 状态。
- 暂不支持远程 git 源，仅本地 source checkout；新增 5 个 update 测试（总 79），全量通过。


## 0.9.0 — 2026-12-19（本地预览）

- 实现日志轮转：`logs archive [--dry-run] [--task] [--run]`，旧 run 日志压缩为 `.harness/logs/archive/<task>/<run>.tar.gz`，保留 `check.json` 与 `archived.json` 桩及 archive index。
- 保留规则：保护 `last_check.id`、最新/`keep_latest_runs` 内 run；支持 `compress_after_days / keep_days / max_runs_per_task / max_total_mb / max_events_mb / enabled / archive_dir` 配置。
- `events.jsonl` 超过大小阈值自动 gzip 轮转；`check` 结束自动尝试归档，幂等且不改变 check 结果。
- `logs summary` 增加 `archived_run_count`；`logs show` 返回 `archived` 桩与 `archived_files`。
- 新增 7 个归档测试（总 74）；设计文档更新为已实现版 `development/releases/v0.9-log-rotation.md`。

## 0.8.0 — 2026-12-19（本地预览）

- 新增自动任务进度分析 `progress.auto.json`：任务状态写入后自动刷新，含 latest check、check_is_current、子任务、最近 checkpoint/阻塞和 `next_actions`。
- `task progress <id>` 新增 `derived` 现场派生分析；contract/role prompt 提醒 Agent 使用它，避免依赖手工更新 `context.md`。
- `save_task` 自动写进度，upgrade 会为旧任务补齐；`progress.auto.json` 排除出 evidence fingerprint（不改变 check 有效性）。
- 新增 3 个测试（总 67）；新增日志轮转设计文档（尚未实现）。

## 0.7.0 — 2026-12-19（本地预览）

- 按用户要求移除内置 skill 与内置 MCP：不再生成 `.opencode/skills/harness-*`、`.opencode/opencode.jsonc`、`.harness/skills/index.json`、`.harness/mcp/index.json`。
- 删除 `harnesskit/mcp_server.py` 与 `mcp-server` CLI；doctor 不再输出 `skills` / `mcp_config_present`。
- v0.4–v0.6 升级时自动移除旧内置文件（保留未识别的用户自定义 skill/MCP 配置）；`manifest` 不再管理这些路径。
- 原有 v0.3 任务入口（OpenCode commands/agents、Codex `.agents/skills/harness-*`）保留。
- 记忆、日志脱敏、logs CLI、checkpoint/handoff 等其他 v0.4–v0.6 能力不受影响；64 个测试通过。
- 修复 analyze/upgrade 后 `.harness/project.md` 的自动摘要（含 input_digest）不更新：现在刷新自动区并保留人工补充区；doctor 会提示摘要过期。


## 0.6.0 — 2026-12-19（本地预览）

- gate 日志、worker.log、prompt.md、check.json、worker.json 写入时自动脱敏常见敏感值（password/token/API keys/private key/URL 密码/Bearer/JWT 等）。
- 新增 `logs summary / show / audit / sanitize` CLI；doctor 增加日志安全审计统计与 warning；MCP 增加 `harness_logs_summary`。
- init/upgrade 生成 `.harness/.gitignore`（忽略 backups/ 与 .lock/）；升级和 upgrade 自动清洗旧 run 日志，且 sanitize 不保留含原始秘密的备份。
- 更新 .harness/logs/README.md（旧默认文档会安全迁移）；`check.json` 记录 `redactions` 计数。
- 新增 6 个日志脱敏测试（总 64），全量测试通过。

## 0.5.0 — 2026-12-19（本地预览）

- 新增实际可用的项目记忆：`memory add/list/search/show/approve/supersede/stale`；支持 lesson / decision、candidate → active 生命周期、按 tag/status 过滤和关键词检索。
- 新增内置 `harness-memory` skill（共 7 个）；CONTRACT/角色 prompt 增加按需检索与引用规则。
- 内置 MCP 新增只读 `harness_memory_search`、`harness_memory_get`、`harness_task_progress_get`。
- 新增 `task claim / checkpoint / handoff / progress`：`progress.json` + 只追加 `handoffs/H-*.md`，记录 owner、branch/commit、done/verified/not_done/blockers/next_steps。
- `progress.json`、`handoffs/` 排除出 `evidence_fingerprint`；checkpoint 不改 validation status。
- `doctor` 新增 `memory` 统计、candidate/stale 警告和 `task_count`；任务索引补充 owner、last_progress_at、next_steps。
- 修复 `doctor` 内部变量遮蔽并补充 6 个新测试；全量 58 个测试通过。

## 0.4.0 — 2026-12-19（本地预览）

- 新增只读项目分析：`analyze` / `init` 生成 `.harness/profile.json`、`.harness/analysis/*.md` 和项目专属 `project.md` 摘要。
- 识别 Node/TypeScript 等 manifest 的 stacks、runtime、scripts，自动挑出不会改源码的 gates；明确列出无测试、无 git、未实测等 gaps。
- 新增 `roles/index.json`、`workflows/index.json`、`tasks/index.json` 与 `logs/events.jsonl`；任务支持 `depends_on` / `priority` / `tags` / `workflow` 与 `task next`。
- 新增 `memory/`、`prompts/`、`extensions/`、`wiki/` 的项目内骨架；`analysis`、`memory`、`logs` 不进入 manifest 受管哈希。
- OpenCode 模式新增 6 个内置 skill 到 `.opencode/skills/harness-*/SKILL.md`，并新增内置 `harness` stdio MCP server（只读工具）及 `.opencode/opencode.jsonc` 注册。
- 支持 `task delegate --review-required`、`task review` 及 `collect` 审查校验；`tasks/<id>/runs/` 位置不变。
- 仍为 Python 标准库运行时；v0.3.1 的项目数据保持可读，`upgrade` 重写旧占位 `project.md`，不覆盖人工内容。

## 0.3.1 — 2026-10-18

- 修复 Windows 下 CRLF 换行导致托管规则误报冲突的问题，并保持原有换行风格。
- 修正 Windows 路径断言，关闭矩阵 fail-fast 以便完整反馈各平台结果。

## 0.3.0 — 2026-10-18

- 新增 POSIX install.sh：公开 Git 仓库下载、固定版本、branch/tag/commit 选择、自动 init/upgrade、工具选择及 dry-run。
- 安装前检查 Python/Git 与版本匹配，临时 checkout 自动清理；安装继续沿用冲突保护与备份恢复。
- manifest/status 新增 Git 安装来源 repository/ref/commit；来源变化可恢复，本地安装明确标识来源未提供。
- 补充公开仓库发布文档和真实本地 Git 下载的端到端测试；默认排除本地备份及执行日志。

## 0.2.0 — 2026-10-18

- init/upgrade 自动安装四种任务入口：Claude Code / OpenCode 的项目级 /harness-* 命令，以及 Codex 的项目级 $harness-* Skills。
- 命令与技能文件纳入已有版本、哈希、冲突保护及备份恢复流程；doctor 展示具体入口和安装状态。
- Codex 采用 .agents/skills，不写入已弃用的用户级 custom prompts；TRAE 继续显式接入。

## 0.1.0 — 2026-10-18

- 新增存量项目安装、预览、升级、哈希检测、备份和可逆恢复。
- 新增 CLI / 项目 / schema / 任务版本识别与多项目扫描。
- 新增 Claude Code、Codex、OpenCode 规则入口和 TRAE 手动接入说明。
- 新增九种角色、四种工作流、持久化任务、依赖交接与结果回收。
- 新增真实质量门禁、有界 Loop、超时、停滞检测及交付前证据有效性检查。
