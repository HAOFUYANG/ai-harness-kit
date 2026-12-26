# 导入来源记录

- 规范包 ID：`enterprise-harness`
- 标题：企业级设计与开发规范
- 导入日期：2026-12-20
- 来源：用户提供的 `asset-vault-master` 本地快照
  - 原路径：`/Users/haofuyang/Downloads/asset-vault-master`
  - 源快照文件数：23
  - 源快照摘要：`sha256:381229c8a64671f9df1e2b7a66b2414f9e24cd469a03450679ab59538caa8fe3`
- 适用技术域：通用设计与需求规范；实现检查保留 Java/Spring/MySQL 通用条目
- 许可证：源快照没有 LICENSE 文件，需使用前向来源方确认。

## 调整说明

- 导入时保留了设计/实现规范 Markdown、场景索引和来源记录。
- 1.6.0 清理过度定制化文档：移除 `conceptual-design-standard.md`（特定企业概设/投产批次模板）、`architecture-standard.md`（aPaaS/service-a/b/c 参考基线）、`tech-stack-standard.md`（aPaaS 技术栈基线）、`api-design-standard.md`（组织内通讯规范）、`ui-design-standard.md` 与 `ui-structure-reference.md`（特定 AntD/L1-L3 页面基线）、`unit-test-standard.md`（内部父 POM + JUnit/Mockito 基线）、`project-init-standard.md`（内部父 POM/私服/固定包骨架）。
- 当前保留：`general-principles-standard.md`（已去除企业概设模板依赖）、`prd-standard.md`、`requirement-iteration-standard.md`、`domain-design-standard.md`、`data-design-standard.md`、`system-quality-standard.md`、`java-coding-standard.md` 与索引 `README.md`。
- 原始 HTML 视觉参考、hooks、gates、上游 `CLAUDE.md`、`AGENTS.md`、`SKILL.md` 和 `source.json` 保留在源码仓库 `development/standards-reference/`，不属于本 Markdown 规范包。
- workflow / role 的文档路由在 `harnesskit/standards_catalog.json`，不放在标准正文目录。
