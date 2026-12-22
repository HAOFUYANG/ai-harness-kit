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

在 quick 流程中，标准范围进一步收紧：只保留 `general-principles-standard.md` 加当前角色的
一份主规范（backend 为 `java-coding-standard.md`，qa 为 `unit-test-standard.md`），
其余角色规范放入 `optional_read`。complex 才会使用 9 份核心设计规范加角色专题。
`starlink-task` 的 developer 默认以设计总纲为必读，前端/后端编码与测试规范按改动面进入可选读取。

## 项目自己的标准包

项目特有的通用开发场景规范应放在 custom 层，而不是 prompt：

```text
.harness/custom/
├── standards_catalog.json          # 用户自己的标准包路由（元数据在标准目录外）
└── standards/
    └── project-payment/
        ├── INDEX.md
        └── api-change.md
```

`standards_catalog.json` 的结构和内置 catalog 相同：

```json
{
  "schema_version": 1,
  "packs": {
    "project-payment": {
      "title": "支付项目开发场景规范",
      "entry": "INDEX.md",
      "documents": {
        "api-change.md": {"title": "接口变更场景", "when": "修改接口或 DTO 时"}
      },
      "workflows": {
        "complex": {"must_read": ["api-change.md"], "optional": []}
      },
      "roles": {
        "backend": {"must_read": ["api-change.md"], "optional": []}
      }
    }
  }
}
```

在自定义 workflow 的 `context_policy.standard_packs` 中加入它即可：

```json
"standard_packs": ["enterprise-harness", "project-payment"]
```

`task context` 会把匹配的 custom 文档与内置规范一起放进 `standards.must_read` /
`optional_read`，每条带 `pack` 和 `origin: custom`。标准文档仍只允许 Markdown；
catalog 是用户文件，不在 `standards/` 目录里。custom workflow 的 `context_policy`
引用了不存在的标准包时，`load_catalog` 会产生 `unknown-standard-pack` issue，
`doctor` / 升级前校验会报告，`task context` 也会给出 `standards.missing`。

## 适用性

企业规范默认面向 Java 17 / Spring Boot / MySQL / aPaaS，前端为 Vue 3 + Ant Design Vue。
技术栈不匹配时只借鉴检查方法，不照搬具体实现约束。规范是受管文件，升级会更新，不要直接手改；
团队自己的补充写进 `.harness/project.md` 人工补充区。
