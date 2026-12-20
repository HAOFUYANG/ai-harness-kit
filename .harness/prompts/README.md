# prompts/

这里是**共享 prompt 片段**和**任务文件模板**，不是新的角色系统。

- 内置角色在 `.harness/roles/*.md`；内置 workflow 在 `.harness/workflows/*.md`；
- 用户新增或覆盖的定义放 `.harness/custom/{roles,workflows}/*.json`，由 `index.json` 统一指向；
- 这里放所有角色共享的硬规则，以及 `task new` / `delegate` 用到的人类可读模板。

读取顺序：CONTRACT.md → project.md → 当前角色 prompt → 相关 analysis → 当前任务文件。
不要把本目录当成完成证明；完成证据仍由 `check` / `runs` 提供。
