# Context Pack 与文件覆盖

`task context <任务编号> --role <角色>` 返回一个紧凑的 JSON 索引。它不写文件，
并区分 `must_read`（必须读）、`optional_read`（需要参考时再读），同时通过
`context_policy.required_reads` / `reference_reads` / `deferred_reads` 说明三级阅读策略。

所有内置 workflow 的步骤都声明了 `roles`。`task context` 返回的 `steps` 只列出当前角色参与
的步骤（未声明 `roles` 的步骤对所有角色可见），每项含 `id`、`title`、`roles` 以及可选的
`description` / `uses`；`steps_total` 是该 workflow 的全部步骤数。省略 `--role` 时默认使用
`lead`（该 workflow 没有 `lead` 时用其声明的首个角色），自动把对应角色 prompt 加入
`must_read`，并在 `role.defaulted` 标出这是默认角色。

## 会自动进入上下文的资料

| 文件 | 位置 |
|---|---|
| 项目入口 | `.harness/project.md`、任务 `brief.md`；`CONTRACT.md` 在 `contract_read: required` 的 workflow（如 `starlink-task-complex`）必读，在 `contract_read: reference` 的 `starlink-task-quick` 只放 `optional_read` |
| 当前任务文档 | `tasks/<分支>/<序号>-<时间>-<简称>/brief.md` 必读（旧任务仍在 `tasks/<id>/`）；`plan.md` / `context.md` 仅在 workflow 的 `required_artifacts` 声明时必读（`starlink-task-complex` 含 `plan.md`，`starlink-task-quick` 不含），否则存在时只放 `optional_read` |
| 当前 workflow / role prompt | `.harness/roles/*.md`（custom 时是 JSON）必读；workflow 的步骤与上下文策略在 `task new` 时已内嵌进 `brief.md`，单独的 `.harness/workflows/*.md`（custom 时为 workflow JSON）只放 `optional_read`，需要核对原文时再读 |
| 按 workflow / role 选择的标准规范 | `.harness/standards/**` 和 `.harness/custom/standards/**`（仅 `standard_packs` 非空的 workflow，如 `starlink-task-complex`）；项目 `profile.json` 声明的技术栈与标准包 `stack` 声明不匹配时，该包的 `must_read` 降级为 `optional_read` 并带 `downgraded: true` 与 `packs[].stack_mismatch` 说明；profile 缺失或为空时不做降级 |

`optional_read` 只列出存在且当前角色可能需要参考的少量文件：`contract_read: reference` 时的
`.harness/CONTRACT.md`、`.harness/profile.json`、`.harness/config.json`、当前任务的 `context.md` /
`plan.md` / `progress.json` / `delivery.md`、已有 `handoffs/H-*.md`、单独的 workflow prompt、
标准包入口以及标准映射中的可选文档。
README、TRAE 适配说明、各类索引等不再默认进入 `optional_read`，需要时直接读文件。

## 验证范围（`verification`）

`task context` 额外返回 `verification`，让 Agent 在动手前知道本次 `check` 会跑什么：

- `gates`：本次实际会运行的门禁（按 `compile → typecheck → lint → style → format → test →
  integration → e2e → generic` 排序），每项含 `name` / `stage` / `argv` / `cwd` /
  `timeout_seconds` / `available`（命令是否可在本机解析，未安装依赖时为 `false`）。
- `skipped_gates`：被跳过的门禁及原因，`build_not_run` 表示 `stage: build`（内置 workflow
  始终不运行 build）；`stage_not_selected` 表示被 workflow 的 `check_stages` 过滤。
- `check_stages` / `allow_empty` / `runnable` / `notes`：自定义 workflow 可通过
  `context_policy.check_stages`（非空、不能包含 `build`）限制阶段；内置 quick / complex 不设置，
  运行同一组由项目识别生成的 gate。`notes` 汇总 `profile.json.verification_notes`（例如前端暂不生成
  单测/E2E、build 脚本被忽略、watch 脚本被跳过、unittest 回退等）。
- 没有可运行 gate 时 `runnable: false`；`check` / `loop` 会明确报错，除非 `.harness/config.json`
  显式设置 `"gates_policy": {"allow_empty": true}`（`check.json` 记录 `no_gates_acknowledged`）。
- `check --dry-run` 只输出同样结构的计划，不创建 run、不修改任务状态。
- `check.json` 额外记录 `workflow`、每个 gate 的 `stage` / `cwd`（不可用时带 `unavailable: true`
  与 `error`）、以及 `skipped_gates`；`delivery.md` 会写明实际运行与被跳过的验证范围。

## 方案确认（`plan_approval`）

`starlink-task-complex` 内置 `plan_approval: true`（自定义 workflow 可在 JSON 中声明
`plan_approval: true` 启用同一机制）。`task context` 会返回 `plan_approval` 对象：
`required`、`plan_ready`、`approved`、`stale`、`confirmed_by`、`summary`、`at`。
`progress.auto.json` 同样包含该字段，并在未确认时把 `state` 标为 `needs_plan_approval`。

- 实现前先把方案写入 `plan.md`，向用户展示并等待明确确认；**用户未确认前不得开始开发**，
  非交互运行无法取得确认时停在方案阶段并报告等待确认，不得伪造确认。
- 用户确认后执行 `python3 .harness/run.py task approve-plan <id> --confirmed-by "<确认人/来源>" [--summary "..."]`，
  记录 `plan_approval`、`plan_digest` 与 `task.plan_approved` 事件。
- `plan.md` 仍为空/模板时 `approve-plan` 拒绝；`plan.md` 修改后原确认失效（`stale: true`），
  必须重新请求确认。未确认、未完成方案或确认失效时，`check` / `loop` 拒绝执行。
- `starlink-task-quick` 不要求 `plan.md` 或方案确认：需求明确时形成实现方案后可直接自主开发，
  仅遇到需求不确定、约束冲突、方案取舍或高风险时向用户提问。

## 不会自动进入上下文的文件

- 未被当前 workflow / role 映射选中的标准文档，以及 `starlink-task-quick` 的标准包正文与索引
- 其他角色、其他 workflow、未使用的 custom workflow / role 定义、无关角色 prompt
- `logs/events.jsonl`、`tasks/*/runs/`、`backups/`、`manifest.json`、runtime 代码
- 无关历史任务交付、模块资料与 run 日志
- `development/` 和 `standards/` 源仓库维护资料

这些文件并非丢失：需要时通过 `task progress`、`logs ...` 或直接读文件查看。
`.harness/analysis/` 已删除；`analyze` 现在只生成 `.harness/profile.json` 和 `.harness/project.md`，不再生成分析主题文档。
`task context` 的 `standards.missing` / `optional_read` 会把缺失项显式暴露出来。
Harness 不创建子任务 / 子 Agent、agent 适配文件、prompts 模板或角色索引；角色由当前会话按 workflow 的 `steps` 依次执行。
通用规则只写 `.harness/CONTRACT.md`；role / workflow 文件只写自己的差异，不再重复共享规则。

编码工作流只有两个：

- **`starlink-task-quick`（`minimal-just-in-time`）**：must_read 只有 `project.md`、`brief.md`
  和角色 prompt（workflow 步骤已内嵌在 brief.md）；`CONTRACT.md`、`profile.json`、`config.json`、`context.md` 在需要时参考；
  企业标准包、全量分析、无关历史和 run 日志默认不读。不要求 `plan.md` 或 required evidence；
  需求明确时形成实现方案后可直接自主开发，无需等待用户确认（不确定或需要取舍时再向用户提问）。
  如果触达跨模块、公共接口、迁移、安全权限或根因不明的复杂缺陷，先
  `task reclassify <id> starlink-task-complex`（切换后需先补方案并取得用户确认）。
- **`starlink-task-complex`（`survey-then-decide`）**：must_read 含 `CONTRACT.md`、`project.md`、
  `brief.md`、`plan.md`、角色 prompt 以及当前 workflow / 角色的标准 `must_read`（技术栈不匹配时降级为 optional）；
  `context.md`、`progress.json`、handoffs、`profile.json`、`config.json`、标准 `optional_read`
  与相关历史交付需要时参考；run 日志、无关历史/模块、整份规范包和无关角色 prompt 默认不读。
  流程要求 `requirements` / `architecture` / `risks` / `verification` 证据，并由 `review` 步骤完成审查。
  实现前必须完成 `plan.md` 并取得用户明确确认（`task approve-plan`），未确认前不得开始开发，
  未确认或方案变更后不能通过 `check` / `loop`。
  custom workflow 仍可通过 `skill_files` 声明附带 skill，内置 workflow 不再附带。

历史任务默认不读；只有存在 `depends_on`、文件/接口/tag 重叠或重复故障时，才 `task list` 后定向读取相关交付与检查证据。
`check` 的 `source_fingerprint` 覆盖源码、配置、`project.md`、`brief.md`、`plan.md`、验收标准和非受管文件；
任务记录型文档 `context.md`、`delivery.md`、`progress*.json` 与 `task.json` 不计入指纹，因此 check 通过后
继续在 `context.md` 记录发现/结论不会让 `finish` 失效；改动源码、配置、`plan.md` 或验收标准仍需重新 `check`。
门禁运行产物不会误触发“源码已变化”：`.pytest_cache` / `.mypy_cache` / `.ruff_cache` / `coverage` /
`htmlcov` / `target` / `.gradle` / `out` / `.nuxt` / `.svelte-kit` / `.pyc` / `.coverage*` 等默认忽略，
gate 还可用 `produces` 声明额外输出目录；门禁子进程默认注入 `PYTHONDONTWRITEBYTECODE=1`、`NO_COLOR=1`、
`CI=1`（不覆盖已有环境变量），并支持 `cwd` 指向项目内子目录。
升级前的任务（`quick` / `bugfix` / `starlink-task` / `complex`）仍可 `task context` 和 `finish`：
解析到对应新 workflow 并在 `workflow.legacy_from` 标出旧 id；新建任务只接受新的三个 id。

## 自定义标准包

项目特有规范放在 `.harness/custom/standards/<pack-id>/`（Markdown），
路由放在 `.harness/custom/standards_catalog.json`。在自定义 workflow 的
`context_policy.standard_packs` 中加入 pack id 后，`task context` 会合并
`origin: custom` 的文档。详见 [标准包与上下文](standards.md)。
