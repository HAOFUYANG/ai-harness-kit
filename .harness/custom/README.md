# custom/ — 用户自定义定义

这里的内容归你所有，升级 Harness 不会覆盖或删除。

- `roles/<id>.json`：新增角色
- `workflows/<id>.json`：新增工作流程，`steps[].uses` 可声明 `skill` / `mcp` / `doc` 等引用
- `prompts/`：你自己的提示词、检查清单、文档，可在 step 里用 `{"type": "doc", "target": "..."}` 引用

要改写内置角色/流程，用同名文件并显式写 `"overrides": "<id>"`。
不写 `overrides` 的同名文件会作为冲突报出，不会悄悄覆盖内置定义。

最小角色示例（`custom/roles/security-reviewer.json`）：

```json
{
  "title": "安全审查",
  "description": "从权限、机密性和攻击面审查变更。",
  "context_topics": ["overview", "conventions", "quality", "risks"],
  "instructions": "先读 brief 与相关 diff，再逐条列出安全发现。"
}
```

最小工作流示例（`custom/workflows/security-review.json`）：

```json
{
  "title": "安全审查",
  "roles": ["lead", "security-reviewer", "reviewer"],
  "steps": [
    {"title": "确认改动范围与威胁模型", "roles": ["lead"]},
    {"title": "执行安全检查", "roles": ["security-reviewer"],
     "uses": [{"type": "skill", "target": "security-review"}]},
    {"title": "独立复核并交付", "roles": ["reviewer"],
     "uses": ["mcp:security-scanner"]}
  ],
  "deliverables": ["安全审查结论", "修复建议与残余风险"]
}
```

`uses` 只是**声明引用**，Harness 本身不会自动调用 skill/MCP；由宿主工具或代理按实际能力执行。
`type` 是开放的命名空间（例如以后的 `prompt`、`tool` 或自定义能力），升级器只校验形状，不需要为每种引用改代码。
