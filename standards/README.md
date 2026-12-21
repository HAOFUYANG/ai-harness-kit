# Standards packs

这里只存放 **Markdown 规范正文**，供业务项目通过 Harness 的 `context_policy` 按需读取。

## 当前规范包

- [enterprise-harness](enterprise-harness/INDEX.md) — 从 `asset-vault-master` 导入的
  企业级设计/开发规范（Java/Spring、API、数据、质量、单元测试、前端 UI 等）。

## 目录约定

```text
standards/
└── enterprise-harness/
    ├── INDEX.md                 # 规范包入口
    ├── PROVENANCE.md            # 来源、导入日期和摘要
    └── design-rules/            # 规范正文与场景索引
        ├── README.md
        └── *.md
```

规则：

- `standards/` 下只允许 `.md` 文件，不放 skill、脚本、HTML 或 JSON 元数据。
- 安装时 `standards/` 会复制到业务项目 `.harness/standards/`，作为受管 Markdown 文件。
- workflow / role 到文档的映射放在 `harnesskit/standards_catalog.json`，安装后随 runtime
  放在 `.harness/runtime/harnesskit/standards_catalog.json`；它不在标准目录里。
- 原始 hooks、gates、HTML 视觉参考、上游 `CLAUDE.md` / `AGENTS.md` / `SKILL.md` 和
  `source.json` 是来源材料，已移到源码仓库的 `development/standards-reference/`，
  不随标准包安装，也不是运行配置。
- 需要执行的门禁仍写在项目的 `.harness/config.json`；`standard_packs` 只决定读哪些规范。
- 项目自己的标准包放 `.harness/custom/standards/<pack-id>/`（纯 Markdown），路由写
  `.harness/custom/standards_catalog.json`，不放进这里。
- 企业规范默认面向 Java / Spring Boot / MySQL / aPaaS 与 Vue 3 + Ant Design Vue；
  技术栈不匹配时只借鉴检查方法，不照搬具体实现约束。
