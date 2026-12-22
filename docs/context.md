# Context Pack 与文件覆盖

`task context <任务编号> --role <角色>` 返回一个紧凑的 JSON 索引。它不写文件，
并区分 `must_read` 与 `optional_read`。

## 会自动进入上下文的资料

| 文件 | 位置 |
|---|---|
| 工程协作契约、项目入口 | `.harness/CONTRACT.md`、`.harness/project.md` |
| 当前任务文档 | `tasks/<id>/brief.md`、`context.md`、`task.json`；`plan.md` 必读于 complex 等非 quick 流程，quick 只放 `optional_read` |
| 当前 workflow / role prompt | `.harness/workflows/*.md`、`.harness/roles/*.md`；custom 时是 JSON 路径 |
| 按 workflow policy 选择的项目分析 | `.harness/analysis/<topic>.md` |
| 按 workflow / role 选择的标准规范 | `.harness/standards/**` 和 `.harness/custom/standards/**` |

`optional_read` 还提供未被 policy 设为必读、但当前 role 的 `context_topics` 声明的分析文档，
以及 `.harness/profile.json`、`analysis/index.json`、`analysis/notes.md`、
`.harness/README.md`、`.harness/config.json`、`custom/README.md`、`prompts/README.md`、
`logs/README.md`、`update/README.md`、`adapters/trae.md`、当前任务的 `progress.json`、
`delivery.md`、已有 `handoffs/H-*.md`、子任务的 `handoff.md` / `result.md` / `review.md`、
标准包入口，以及标准映射中的可选文档。

## 不会自动进入上下文的文件

- 未被当前 workflow policy 选中的 `analysis/*.md`（避免全量加载）
- 未被当前 workflow / role 映射选中的标准文档
- 其他角色、其他 workflow、未使用的 custom workflow / role 定义
- `.harness/prompts/templates/*.md`：文档模板参考，不作为执行指令读取
- `logs/events.jsonl`、`tasks/*/runs/`、`backups/`、`manifest.json`、runtime 代码
- `development/` 和 `standards/` 源仓库维护资料

这些文件并非丢失：需要时通过 `task progress`、`logs ...` 或直接读文件查看。
`task context` 的 `standards.missing` / `optional_read` 会把缺失项显式暴露出来。
通用规则只写 `.harness/CONTRACT.md`；role / workflow 文件只写自己的差异，不再重复共享规则。

`quick` 的入口提示是精简版：不预先要求 delegate、独立 review、required evidence 或 plan；
如果触达跨模块、公共接口、迁移、安全权限等升级条件，先 `task reclassify <id> complex`。

## 自定义标准包

项目特有规范放在 `.harness/custom/standards/<pack-id>/`（Markdown），
路由放在 `.harness/custom/standards_catalog.json`。在自定义 workflow 的
`context_policy.standard_packs` 中加入 pack id 后，`task context` 会合并
`origin: custom` 的文档。详见 [标准包与上下文](standards.md)。
