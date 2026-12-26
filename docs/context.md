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
| 当前 workflow / role prompt | `.harness/workflows/*.md`、`.harness/roles/*.md`；custom 时是 JSON 路径 |
| 按 workflow / role 选择的标准规范 | `.harness/standards/**` 和 `.harness/custom/standards/**`（仅 `standard_packs` 非空的 workflow，如 `starlink-task-complex`） |

`optional_read` 只列出存在且当前角色可能需要参考的少量文件：`contract_read: reference` 时的
`.harness/CONTRACT.md`、`.harness/profile.json`、`.harness/config.json`、当前任务的 `context.md` /
`plan.md` / `progress.json` / `delivery.md`、已有 `handoffs/H-*.md`、
标准包入口以及标准映射中的可选文档。
README、TRAE 适配说明、各类索引等不再默认进入 `optional_read`，需要时直接读文件。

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

- **`starlink-task-quick`（`minimal-just-in-time`）**：must_read 只有 `project.md`、`brief.md`、
  workflow prompt 和角色 prompt；`CONTRACT.md`、`profile.json`、`config.json`、`context.md` 在需要时参考；
  企业标准包、全量分析、无关历史和 run 日志默认不读。不要求 `plan.md` 或 required evidence；
  如果触达跨模块、公共接口、迁移、安全权限或根因不明的复杂缺陷，先
  `task reclassify <id> starlink-task-complex`。
- **`starlink-task-complex`（`survey-then-decide`）**：must_read 含 `CONTRACT.md`、`project.md`、
  `brief.md`、`plan.md`、workflow / 角色 prompt 以及当前 workflow / 角色的标准 `must_read`；
  `context.md`、`progress.json`、handoffs、`profile.json`、`config.json`、标准 `optional_read`
  与相关历史交付需要时参考；run 日志、无关历史/模块、整份规范包和无关角色 prompt 默认不读。
  流程要求 `requirements` / `architecture` / `risks` / `verification` 证据，并由 `review` 步骤完成审查。
  custom workflow 仍可通过 `skill_files` 声明附带 skill，内置 workflow 不再附带。

历史任务默认不读；只有存在 `depends_on`、文件/接口/tag 重叠或重复故障时，才 `task list` 后定向读取相关交付与检查证据。
升级前的任务（`quick` / `bugfix` / `starlink-task` / `complex`）仍可 `task context` 和 `finish`：
解析到对应新 workflow 并在 `workflow.legacy_from` 标出旧 id；新建任务只接受新的三个 id。

## 自定义标准包

项目特有规范放在 `.harness/custom/standards/<pack-id>/`（Markdown），
路由放在 `.harness/custom/standards_catalog.json`。在自定义 workflow 的
`context_policy.standard_packs` 中加入 pack id 后，`task context` 会合并
`origin: custom` 的文档。详见 [标准包与上下文](standards.md)。
