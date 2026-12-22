# prompts/

这里只放**任务文档的参考模板**，不是新的规则来源，也不是角色/workflow 系统。

- 通用协作规则只在 `.harness/CONTRACT.md`。
- 内置角色在 `.harness/roles/*.md`；内置 workflow 在 `.harness/workflows/*.md`。
- 用户新增或覆盖的定义放 `.harness/custom/{roles,workflows}/*.json`。
- `task new` / `delegate` 会按代码生成正式文件；这里的 Markdown 模板仅供参考，不会自动读取。

完成证据仍由 `check` / `runs` 提供。
