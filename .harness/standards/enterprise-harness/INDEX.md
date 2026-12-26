# 企业级 Harness 规范包

导入日期：2026-12-20
来源：用户提供的 `asset-vault-master`（本地快照，详见 [PROVENANCE.md](PROVENANCE.md)）

## 从哪里开始

- [完整场景索引](design-rules/README.md)
- [导入来源与摘要](PROVENANCE.md)

## 适用范围

这套规范保留通用的需求、领域、数据、系统质量与 Java/Spring 编码规范，用于指导设计产出与实现检查。当业务项目技术栈或约定不匹配时，只借鉴其规则条目与检查方式，不能直接套用具体路径、命名和实现约束；项目自身约定优先。

## 规范结构

- 需求与产品：需求迭代（RIT）→ PRD。
- 设计阶段：设计总纲（GEN）→ 领域（DOMAIN）、数据（DATA）、系统质量（QUAL）。
- 实现检查：系统质量实现检查（OBS / SEC / EXT / PERF）、Java/Spring 编码规范（JAVA / SPRING / BIZ）、数据实现检查（DB / SQL）。
- 每条检查包含：编号、P0/P1/P2、检查项、检查方法、合格标准、证据材料。

## 接入 starlink-harness 的方式

- workflow / role 到文档的映射在 `harnesskit/standards_catalog.json`（随 runtime 安装），不在标准目录内。
- workflow 的 `context_policy.standard_packs` 默认包含 `enterprise-harness`。
- `task context <id> --role <role>` 解析出 `standards.must_read`（并入上下文入口）和 `standards.optional_read`；引用时写明文档路径和规则 ID（例如 `DOMAIN-001`）。
- 默认对应关系：
  - `quick`：不自动注入标准包；需要时按索引查阅设计总纲与当前相关条目。
  - `complex`：先读设计总纲；再按角色读需求、PRD、领域、数据、质量或 Java/Spring 条目。
  - `research`：规范索引；不强制读实现规范。
- 这些规范用来指导阅读与检查，不替代真实源码和命令证据。

## 边界

- 本包是纯 Markdown 文档包，不包含、也不自动执行 hooks、gates 或任何 skill。
- 与特定组织/技术基线强绑定的文档已清理；原上游参考材料保留在源码仓库
  `development/standards-reference/`，不随标准包安装。
- 不把上游 `CLAUDE.md` 覆盖到 starlink-harness 根目录，也不把它当成当前项目入口。
