# Standards reference assets

这里是原本随 `standards/` 一起导入、但**不属于纯 Markdown 标准**的来源材料：

- `enterprise-harness/ui-spec-agent-reference.html`：上游 HTML 视觉参考
- `enterprise-harness/gates/`、`hooks/`：上游检查脚本，未自动启用
- `enterprise-harness/upstream/`：上游 `CLAUDE.md`、`AGENTS.md`、`SKILL.md` 等原文
- `enterprise-harness/source.json`：原始导入元数据

这些文件不安装到业务项目，不是当前运行配置。标准包本身只包含 `standards/**/*.md`；
workflow / role 的阅读路由在 `harnesskit/standards_catalog.json`。
