# 标准包与上下文

企业规范以纯 Markdown 随 Harness 安装到业务项目：

```text
.harness/standards/
└── enterprise-harness/
    ├── INDEX.md                   # 规范包入口
    ├── PROVENANCE.md              # 来源与摘要
    └── design-rules/              # 规范正文总索引 + 各标准
        ├── README.md
        └── *.md
```

标准目录只放 `.md`，不含 skill、脚本、HTML 或 JSON 元数据。
workflow / role 的路由在 `.harness/runtime/harnesskit/standards_catalog.json`。

## 如何生效

内置 workflow 在 `context_policy.standard_packs` 中写明要使用的标准包。开始任务时：

```bash
python3 .harness/run.py task context <任务编号> --role backend
```

`task context` 会读取 runtime 里的 `standards_catalog.json`，返回：

- `standards.must_read`：当前 workflow 和角色适用的文档（也会加入 Context Pack 的 `must_read`）
- `standards.optional_read`：可选参考文档
- `standards.missing`：缺失的包或文档

读取规范时写清文档路径和规则 ID，例如 `API-001`。规范只提供检查依据；
检查是否通过仍以 `.harness/tasks/<id>/runs/` 的真实命令证据和 `check.json` 为准。
原 hooks、gates、HTML 视觉参考和上游 skill/CLAUDE/AGENTS 已移到源码仓库
`development/standards-reference/`，不随标准包安装，也不会自动执行。

## 适用性

企业规范默认面向 Java 17 / Spring Boot / MySQL / aPaaS，前端为 Vue 3 + Ant Design Vue。
技术栈不匹配时只借鉴检查方法，不照搬具体实现约束。规范是受管文件，升级会更新，不要直接手改；
团队自己的补充写进 `.harness/project.md` 人工补充区或 `.harness/analysis/notes.md`。
