# custom/ — 用户自定义定义

这里的内容归你所有，升级 Harness 不会覆盖或删除。

- `roles/<id>.json`、`workflows/<id>.json`：新增角色 / 工作流；覆盖内置定义时写 `"overrides": "<id>"`，否则同名文件按冲突处理
- `standards/<pack-id>/*.md` + `standards_catalog.json`：项目规范包与路由（只放 Markdown，路由 JSON 放在 `custom/` 根目录）
- 工作流 `steps[].uses` 可声明 `skill` / `mcp` / `doc` 引用，Harness 只校验声明、不自动执行

完整示例与字段说明见仓库 `docs/standards.md` 与 `docs/context.md`。
