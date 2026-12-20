# Standards packs

这里存放可从业务项目独立维护、供 Harness 引用的外部规范包。

## 当前规范包

- [enterprise-harness](enterprise-harness/INDEX.md) — 从 `asset-vault-master` 导入的
  企业级设计/开发规范（Java/Spring、API、数据、质量、单元测试、前端 UI 等）。

## 目录约定

```text
standards/
└── enterprise-harness/
    ├── INDEX.md                 # 本仓库内规范包的总入口
    ├── source.json              # 来源、导入日期、内容摘要
    ├── design-rules/            # 规范正文与场景索引
    │   └── README.md
    ├── gates/                   # 可选门禁脚本（原始参考）
    ├── hooks/                   # 可选 hooks（原始参考）
    └── upstream/                # 上游总纲/入口/技能原稿（仅作来源参考）
```

## 使用边界

- 这里是源仓库的标准包，不是业务项目的 `.harness` 运行目录；后续会由安装/上下文策略
  按项目适用性复制或引用。
- 当前导入**尚未**自动接入 `workflows/*.json.context_policy` 或 `task context`，也**不**自动
  修改项目根目录的 `CLAUDE.md` / `AGENTS.md`。
- 原始 hooks、gates 先保留为可追溯参考资料；接入前需要按本项目路径和失败语义适配。
- 业务项目特有补充应放在该项目的 `.harness/custom/standards/`，不要改这里的企业标准原文。
