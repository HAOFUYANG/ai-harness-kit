# 标准包与上下文

企业规范随 Harness 安装到业务项目：

```text
.harness/standards/
├── index.json                       # 已安装规范包注册表
└── enterprise-harness/
    ├── context-map.json             # workflow + role → 规范文档
    ├── design-rules/README.md       # 规范正文总索引
    └── design-rules/*.md
```

## 如何生效

内置 workflow 在 `context_policy.standard_packs` 中写明要使用的标准包。开始任务时：

```bash
python3 .harness/run.py task context <任务编号> --role backend
```

`task context` 会读取 `context-map.json`，返回：

- `standards.must_read`：当前 workflow 和角色适用的文档（也会加入 Context Pack 的 `must_read`）
- `standards.optional_read`：可选参考文档
- `standards.missing`：缺失的包或文档

读取规范时写清文档路径和规则 ID，例如 `API-001`。规范只提供检查依据；
检查是否通过仍以 `.harness/tasks/<id>/runs/` 的真实命令证据和 `check.json` 为准。
原文 hook / gate 脚本仍是参考资产，不会自动执行。

## 适用性

企业规范默认面向 Java 17 / Spring Boot / MySQL / aPaaS，前端为 Vue 3 + Ant Design Vue。
技术栈不匹配时只借鉴检查方法，不照搬具体实现约束。规范是受管文件，升级会更新，不要直接手改；
团队自己的补充写进 `.harness/project.md` 人工补充区或 `.harness/analysis/notes.md`。
