# 设计与开发规范

本目录保留通用的设计、质量与编码规范，供 Agent 按场景按需加载，避免一次读入全部文档。

> 已清理与特定组织、内部技术基线或特定前端/测试框架强绑定的文档（aPaaS 技术栈、内部工程初始化、组织通讯 API、UI 页面基线与 JUnit/Mockito 基线等）。技术栈相关的实现约束请以项目自身约定和 `.harness/project.md` 为准。

## 目录

| 规范文档 | 说明 | 条目 |
| -------- | ---- | ---- |
| [设计总纲](general-principles-standard.md) | 常见设计错误、设计产出章节、依赖关系与设计原则 | GEN-001 ~ 005 |
| [PRD 编写规范](prd-standard.md) | 产品概述、功能规格、业务规则、验收标准、追溯矩阵 | PRD-001 ~ 009 |
| [需求迭代说明书编写规范](requirement-iteration-standard.md) | 项目级需求档案：新增/变更/取消登记、迭代累积、追溯矩阵 | RIT-001 ~ 008 |
| [领域设计规范](domain-design-standard.md) | 实体/值对象/聚合识别、领域模型图、用例图 | DOMAIN-001 ~ 009 |
| [数据设计规范](data-design-standard.md) | E-R、DDL、类图、时序图、状态图、数据流图；MySQL/ORM 实现检查 | DATA-001 ~ 010、DB、SQL |
| [系统质量设计规范](system-quality-standard.md) | 密码安全、敏感数据、接口安全、缓存、可观测性、性能稳定性 | QUAL、OBS、SEC、EXT、PERF |
| [Java / Spring Boot 编码规范](java-coding-standard.md) | Java 编码基础、Spring 配置与组件、事务与业务逻辑 | JAVA、SPRING、BIZ |

## 检查使用说明

实现检查使用以下字段与优先级：

| 字段 | 说明 |
| ---- | ---- |
| 检查项 | 开发人员必须落实的具体要求 |
| 检查方法 | 评审人员、测试人员或流水线可采用的核验方式 |
| 合格标准 | 判断是否通过的明确标准 |
| 证据材料 | 需要提交或保留的证明材料 |

| 优先级 | 含义 |
| ------ | ---- |
| P0 | 强制项，未通过不得合并或发布 |
| P1 | 重要项，原则上必须通过，确有例外需说明原因 |
| P2 | 改进项，应在本次或后续迭代中持续治理 |

规范目标是将要求转为可执行、可检查、可追溯的明细。研发、Code Review、测试准入、发布准入均可按清单逐项核对；与项目技术栈不匹配时只借鉴检查方法，不照搬实现约束。

## 快速索引

| 场景 | 加载文档 / 条目 |
| ---- | --------------- |
| 开始设计，确认章节与原则 | [设计总纲](general-principles-standard.md) |
| 编写或评审 PRD | [PRD 编写规范](prd-standard.md) |
| 建立或维护项目需求档案 | [需求迭代说明书编写规范](requirement-iteration-standard.md) |
| 领域建模与用例图 | [领域设计规范](domain-design-standard.md) |
| 数据库、类图、时序图、状态图、数据流图 | [数据设计规范](data-design-standard.md) |
| 安全、权限、缓存、可观测性、性能 | [系统质量设计规范](system-quality-standard.md) |
| Java / Spring Boot 编码与事务检查 | [Java / Spring Boot 编码规范](java-coding-standard.md) |
