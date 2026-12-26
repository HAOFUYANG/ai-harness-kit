# Context Pack 与文件覆盖

`task context <任务编号> --role <角色>` 返回一个紧凑的 JSON 索引。它不写文件，
并区分 `must_read` 与 `optional_read`。

所有内置 workflow 的步骤都声明了 `roles`。`task context` 返回的 `steps` 只列出当前角色参与
的步骤（未声明 `roles` 的步骤对所有角色可见），每项含 `id`、`title`、`roles` 以及可选的
`description` / `uses`；`steps_total` 是该 workflow 的全部步骤数。省略 `--role` 时默认使用
`lead`（该 workflow 没有 `lead` 时用其声明的首个角色），自动把对应角色 prompt 加入
`must_read`，并在 `role.defaulted` 标出这是默认角色。

## 会自动进入上下文的资料

| 文件 | 位置 |
|---|---|
| 工程协作契约、项目入口 | `.harness/CONTRACT.md`、`.harness/project.md` |
| 当前任务文档 | `tasks/<id>/brief.md`、`context.md`、`task.json`；`plan.md` 必读于 complex 等非 quick 流程，quick 只放 `optional_read` |
| 当前 workflow / role prompt | `.harness/workflows/*.md`、`.harness/roles/*.md`；custom 时是 JSON 路径 |
| workflow skill | workflow 的 `skill_files` 声明，例如 `starlink-task` 的 `.harness/skills/starlink-task/SKILL.md` |
| 按 workflow / role 选择的标准规范 | `.harness/standards/**` 和 `.harness/custom/standards/**` |

`optional_read` 还提供 `.harness/profile.json`、`.harness/README.md`、`.harness/config.json`、
`custom/README.md`、`prompts/README.md`、
`logs/README.md`、`update/README.md`、`adapters/trae.md`、当前任务的 `progress.json`、
`delivery.md`、已有 `handoffs/H-*.md`、子任务的 `handoff.md` / `result.md` / `review.md`、
标准包入口，以及标准映射中的可选文档。

## 不会自动进入上下文的文件

- 未被当前 workflow / role 映射选中的标准文档
- 其他角色、其他 workflow、未使用的 custom workflow / role 定义
- `.harness/prompts/templates/*.md`：文档模板参考，不作为执行指令读取
- `logs/events.jsonl`、`tasks/*/runs/`、`backups/`、`manifest.json`、runtime 代码
- `development/` 和 `standards/` 源仓库维护资料

这些文件并非丢失：需要时通过 `task progress`、`logs ...` 或直接读文件查看。
`.harness/analysis/` 已删除；`analyze` 现在只生成 `.harness/profile.json` 和 `.harness/project.md`，不再生成分析主题文档。
`task context` 的 `standards.missing` / `optional_read` 会把缺失项显式暴露出来。
通用规则只写 `.harness/CONTRACT.md`；role / workflow 文件只写自己的差异，不再重复共享规则。

`starlink-task` 是前端 / 后端 / 全栈代码研发流程：`developer` 会读取 workflow skill，`qa` 验证，`reviewer` 独立审查；
步骤通过 `uses` 声明 skill 引用，`task context` 把 workflow 的 `skill_files` 放入 `must_read`。
历史任务默认不读；只有存在 `depends_on`、文件/接口/tag 重叠或重复故障时，才 `task list` 后定向读取相关交付与检查证据。

`quick` 的入口提示是精简版：不预先要求 delegate、独立 review、required evidence 或 plan；
如果触达跨模块、公共接口、迁移、安全权限等升级条件，先 `task reclassify <id> complex`。

## 自定义标准包

项目特有规范放在 `.harness/custom/standards/<pack-id>/`（Markdown），
路由放在 `.harness/custom/standards_catalog.json`。在自定义 workflow 的
`context_policy.standard_packs` 中加入 pack id 后，`task context` 会合并
`origin: custom` 的文档。详见 [标准包与上下文](standards.md)。
