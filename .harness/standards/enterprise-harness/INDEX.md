# 企业级 Harness 规范包

导入日期：2026-12-20
来源：用户提供的 `asset-vault-master`（本地快照，详见 [source.json](source.json)）

## 从哪里开始

- 完整场景索引：[design-rules/README.md](design-rules/README.md)
- 上游铁律与执行协议原文：[upstream/CLAUDE.md](upstream/CLAUDE.md)
- 上游入口原文：[upstream/harness/AGENTS.md](upstream/harness/AGENTS.md)

## 适用范围

这套规范面向 **Java 17 / Spring Boot / MySQL / aPaaS 部署域**，前端面向
**Vue 3 + Ant Design Vue**。当业务项目技术栈不匹配时，只借用其规则条目与检查方式，
不能直接套用具体路径、命名和实现约束。

## 规范结构

- 设计阶段：需求迭代（RIT）→ PRD → 概要设计（CDS）→ 领域、架构、技术栈、API、数据、质量、UI。
- 实现检查：Java/Spring、API 实现、DB/SQL、可观测性、安全、性能、单元测试、UI 实现。
- 每条检查包含：编号、P0/P1/P2、检查项、检查方法、合格标准、证据材料。
- 相关参考：`design-rules/ui-structure-reference.md` 与
  `design-rules/ui-spec-agent-reference.html`。

## 接入 ai-harness-kit 的方式

- `context-map.json` 定义每个 workflow / role 要读的规范文档。
- workflow 的 `context_policy.standard_packs` 默认包含 `enterprise-harness`。
- `task context <id> --role <role>` 解析出 `standards.must_read`（并入上下文入口）
  和 `standards.optional_read`；引用时写明文档路径和规则 ID（例如 `API-001`）。
- 默认对应关系：
  - `quick`：设计总纲；再按角色读 Java / UI / 单测等当前相关条目。
  - `bugfix`：设计总纲、单元测试、系统质量；再按角色补接口、数据或 Java 条目。
  - `complex`：先读需求迭代、PRD、概要设计、架构、API、数据、系统质量、单测；
    架构/前端/后端/测试等角色再读各自专题。
  - `research`：规范索引；不强制读实现规范。
- 这些规范用来指导阅读与检查，不替代真实源码和命令证据；原 hooks / gates 尚未自动启用。

## 重要边界

- 不把上游 `CLAUDE.md` 覆盖到 ai-harness-kit 根目录，也不把它当成当前项目入口。
- 原始 hooks 和 gates 保留在 `hooks/`、`gates/`，尚未自动注册进 Claude Code 或 CI。
- 上游要求的 `ocr scan`、codebase-memory MCP 等外部步骤不在本包里提供实现；
  接入前要先确认工具可用、如何留证和失败时如何处理。
- 原上游部分路径与路径说明按新位置做了调整；`upstream/` 中的文件主要保留语义来源，
  不能直接当运行配置使用。
