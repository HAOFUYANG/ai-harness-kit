# 企业级 Harness 规范包

导入日期：2026-12-20
来源：用户提供的 `asset-vault-master`（本地快照，详见 [PROVENANCE.md](PROVENANCE.md)）

## 从哪里开始

- [完整场景索引](design-rules/README.md)
- [导入来源与摘要](PROVENANCE.md)

## 适用范围

这套规范面向 **Java 17 / Spring Boot / MySQL / aPaaS 部署域**，前端面向
**Vue 3 + Ant Design Vue**。当业务项目技术栈不匹配时，只借用其规则条目与检查方式，
不能直接套用具体路径、命名和实现约束。

## 规范结构

- 设计阶段：需求迭代（RIT）→ PRD → 概要设计（CDS）→ 领域、架构、技术栈、API、数据、质量、UI。
- 实现检查：Java/Spring、API 实现、DB/SQL、可观测性、安全、性能、单元测试、UI 实现。
- 每条检查包含：编号、P0/P1/P2、检查项、检查方法、合格标准、证据材料。
- 唯一 Markdown 参考文档：`design-rules/ui-structure-reference.md`。

## 接入 starlink-harness 的方式

- workflow / role 到文档的映射在 `harnesskit/standards_catalog.json`（随 runtime 安装），
  不在标准目录内。
- workflow 的 `context_policy.standard_packs` 默认包含 `enterprise-harness`。
- `task context <id> --role <role>` 解析出 `standards.must_read`（并入上下文入口）
  和 `standards.optional_read`；引用时写明文档路径和规则 ID（例如 `API-001`）。
- 默认对应关系：
  - `quick`：设计总纲；再按角色读 Java / UI / 单测等当前相关条目。
  - `bugfix`：设计总纲、单元测试、系统质量；再按角色补接口、数据或 Java 条目。
  - `complex`：先读需求迭代、PRD、概要设计、架构、API、数据、系统质量、单测；
    架构/前端/后端/测试等角色再读各自专题。
  - `research`：规范索引；不强制读实现规范。
- 这些规范用来指导阅读与检查，不替代真实源码和命令证据。

## 边界

- 本包是纯 Markdown 文档包，不包含、也不自动执行 hooks、gates 或任何 skill。
- 原上游的 `CLAUDE.md`、`AGENTS.md`、`SKILL.md`，以及 HTML 视觉参考、hooks、gates
  和来源 JSON 已移到源码仓库 `development/standards-reference/`，不随标准包安装。
- 原上游要求的 `ocr scan`、codebase-memory MCP 等外部步骤不在本包里提供实现；
  接入前需先确认工具可用、如何留证和失败时如何处理。
- 不把上游 `CLAUDE.md` 覆盖到 starlink-harness 根目录，也不把它当成当前项目入口。
