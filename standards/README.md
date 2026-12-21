# Standards packs

这里存放可从业务项目独立维护、供 Harness 引用的外部规范包。

## 当前规范包

- [enterprise-harness](enterprise-harness/INDEX.md) — 从 `asset-vault-master` 导入的
  企业级设计/开发规范（Java/Spring、API、数据、质量、单元测试、前端 UI 等）。

## 目录约定

```text
standards/
├── index.json                   # 安装到 .harness/standards/ 的规范包注册表
└── enterprise-harness/
    ├── INDEX.md                 # 规范包总入口
    ├── context-map.json         # 机器可读：workflow + role → 要读的规范文档
    ├── source.json              # 来源、导入日期、内容摘要
    ├── design-rules/            # 规范正文与场景索引
    │   └── README.md
    ├── gates/                   # 可选门禁脚本（原始参考）
    ├── hooks/                   # 可选 hooks（原始参考）
    └── upstream/                # 上游总纲/入口/技能原稿（仅作来源参考）
```

## 使用边界

- 这里是源仓库的标准包；安装时会把整个 `standards/` 复制到项目的 `.harness/standards/`，
  作为受管文件随版本升级。
- 内置 workflow 的 `context_policy.standard_packs` 指向 `enterprise-harness`；
  `task context <id> --role <role>` 读取 `standards/index.json` 和规范包的
  `context-map.json`，把当前 workflow/role 选中的文档加入 `standards.must_read`。
- 规范只是上下文和检查依据，**不会自动执行**原始 hooks、gates，也不自动修改项目根目录的
  `CLAUDE.md` / `AGENTS.md`。需要执行的门禁仍写在项目的 `.harness/config.json`。
- 企业规范默认面向 Java / Spring Boot / MySQL / aPaaS 与 Vue 3 + Ant Design Vue；
  技术栈不匹配时只借鉴检查方法，不照搬具体实现约束。
