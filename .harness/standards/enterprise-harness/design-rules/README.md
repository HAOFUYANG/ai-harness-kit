# 设计与开发规范

本目录同时覆盖**设计阶段产出规范**与 **Java/Spring Boot 实现检查清单**。Agent 应按场景按需加载，避免一次读入全部文档。

**上游快速指引（总纲 / 铁律 / 执行协议，导入来源参考）：**

- [上游 `CLAUDE.md`](../upstream/CLAUDE.md)
- [上游 `AGENTS.md`](../upstream/harness/AGENTS.md)

## 目录

### 设计阶段

| 规范文档                                       | 说明                                                   | 条目               |
| ---------------------------------------------- | ------------------------------------------------------ | ------------------ |
| [设计总纲](general-principles-standard.md)     | 错误行为列表、章节结构、依赖关系、设计原则、不涉及判断 | GEN-001 ~ 005      |
| [PRD编写规范](prd-standard.md)                 | 产品概述、功能规格、业务规则、验收标准、追溯矩阵       | PRD-001 ~ 009      |
| [需求迭代说明书编写规范](requirement-iteration-standard.md) | 项目级需求档案：每次需求新增/变更/取消登记、迭代累积、追溯矩阵 | RIT-001 ~ 008      |
| [概要设计编写规范](conceptual-design-standard.md) | 企业标准概要设计模板：编写目的、需求基本信息、批次变动、应用架构设计 | CDS-001 ~ 015      |
| [领域设计规范](domain-design-standard.md)      | 实体/值对象/聚合识别、领域模型图、用例图               | DOMAIN-001 ~ 009   |
| [系统架构设计规范](architecture-standard.md)   | 逻辑架构、部署架构、技术栈、微服务命名一致性           | ARCH-001 ~ 009     |
| [技术栈规范](tech-stack-standard.md)           | aPaaS 部署域基线：Java17、模块结构、ORM、Feign/Redis   | STACK-001 ~ 007    |
| [API设计规范](api-design-standard.md)          | URI格式、请求方式、单参数、DTO命名、订阅API            | API-001 ~ 010      |
| [数据设计规范](data-design-standard.md)        | E-R图、DDL、类图、时序图、状态图、数据流图             | DATA-001 ~ 010     |
| [系统质量设计规范](system-quality-standard.md) | 密码安全、敏感数据保护、接口安全、缓存策略             | QUAL-001 ~ 007     |
| [UI 设计与前端实现规范](ui-design-standard.md) | Design Tokens、L1/L2/L3、Split、AntD、交互底线、交付域 | UI-001 ~ 010       |
| [页面结构细则](ui-structure-reference.md)      | page-header / Split M 基线布局细则（参考）             | （配合 UI-003~005） |
| [UI Agent 视觉参考](ui-spec-agent-reference.html) | Token / 组件 Demo，浏览器打开对齐（参考）           | （配合 UI-002/006） |

### 实现阶段（由原 `java开发规范` 拆分）

| 规范文档                                       | 说明                                                         | 条目                 |
| ---------------------------------------------- | ------------------------------------------------------------ | -------------------- |
| [系统架构设计规范](architecture-standard.md)   | 工程分层与模块边界实现检查（文末）                           | ARCH-010 ~ 015       |
| [技术栈规范](tech-stack-standard.md)           | 模块边界、ORM 选型、组件引入检查（与设计共用）               | STACK-001 ~ 007      |
| [项目初始化规范](project-init-standard.md)     | 新工程骨架：模块/包结构、命名、配置、Git、验收清单           | INIT-001 ~ 014       |
| [Java/Spring 编码规范](java-coding-standard.md) | Java 基础、Spring Boot 配置与组件、业务事务                  | JAVA / SPRING / BIZ  |
| [API设计规范](api-design-standard.md)          | Controller 与接口实现检查（文末）                            | API-011 ~ 018        |
| [数据设计规范](data-design-standard.md)        | MySQL 建模、ORM/Mapper/SQL 实现检查（文末）                  | DB-001 ~ 013, SQL-001 ~ 007 |
| [系统质量设计规范](system-quality-standard.md) | 可观测性、安全权限、外部调用/缓存/消息、性能稳定性（文末） | OBS / SEC / EXT / PERF |
| [单元测试规范](unit-test-standard.md)          | JUnit5+Mockito 写法 + 测试准入与覆盖检查                     | TEST-001 ~ 013       |
| [UI 设计与前端实现规范](ui-design-standard.md) | 前端实现检查清单（文末 UI-010）                              | UI-010               |

## 检查使用说明

实现检查清单统一使用下列字段与优先级（适用于 JAVA / SPRING / BIZ / ARCH-010+ / API-011+ / DB / SQL / OBS / SEC / EXT / PERF / TEST-007+ / STACK 子检查项 / UI-010）：

| 字段     | 说明                                       |
| -------- | ------------------------------------------ |
| 检查项   | 开发人员必须落实的具体要求                 |
| 检查方法 | 评审人员、测试人员或流水线可采用的核验方式 |
| 合格标准 | 判断是否通过的明确标准                     |
| 证据材料 | 需要提交或保留的证明材料                   |

| 优先级 | 含义                                       |
| ------ | ------------------------------------------ |
| P0     | 强制项，未通过不得合并或发布               |
| P1     | 重要项，原则上必须通过，确有例外需说明原因 |
| P2     | 改进项，应在本次或后续迭代中持续治理       |

规范目标不是替代代码评审，而是将要求转为可执行、可检查、可追溯的明细。研发、Code Review、测试准入、发布准入均可按清单逐项核对。

## 快速索引

### 设计场景

| 场景                         | 条目             |
| ---------------------------- | ---------------- |
| 开始设计，了解章节顺序和原则 | GEN-001 ~ 005    |
| 编写PRD文档                  | PRD-001 ~ 009    |
| 建立 / 维护项目需求迭代说明书 | RIT-001 ~ 008    |
| 编写概要设计（企业标准模板） | CDS-001 ~ 015    |
| 设计领域模型（DDD）          | DOMAIN-001 ~ 006 |
| 绘制用例图                   | DOMAIN-007 ~ 009 |
| 设计逻辑架构和微服务划分     | ARCH-001 ~ 004   |
| 设计部署架构                 | ARCH-005 ~ 006   |
| 选择技术栈                   | ARCH-007、STACK-001 ~ 007 |
| 对齐 aPaaS 部署域工程结构    | STACK-002 ~ 004  |
| 设计发布API                  | API-001 ~ 007    |
| 设计订阅API                  | API-008 ~ 010    |
| 设计数据库表结构             | DATA-001 ~ 003   |
| 设计类图                     | DATA-004 ~ 005   |
| 设计时序图                   | DATA-006 ~ 007   |
| 设计状态图和数据流图         | DATA-008 ~ 010   |
| 密码与敏感数据安全           | QUAL-001 ~ 004   |
| 设计缓存策略                 | QUAL-005 ~ 006   |
| 编写 / 修改前端页面与组件    | UI-001 ~ 010     |
| 对齐 L1/L2/L3 与 Split 布局  | UI-003 ~ 005 + ui-structure-reference.md |
| 对齐主题色与 AntD 组件       | UI-002、UI-006 + ui-spec-agent-reference.html |

### 实现 / Code Review 场景

| 场景                         | 加载文档 / 条目                          |
| ---------------------------- | ---------------------------------------- |
| 新建项目工程（脚手架）       | INIT-001 ~ 014                           |
| 工程分层与模块边界           | ARCH-010 ~ 015、STACK-002                |
| 技术栈/ORM/Feign/Redis 基线  | STACK-001 ~ 007                          |
| Java 编码基础（类型、空值等）| JAVA-001 ~ 011                           |
| Spring 配置、注入、任务、健康检查 | SPRING-001 ~ 008                    |
| 事务、状态流转、审计、重试   | BIZ-001 ~ 007                            |
| Controller / 接口实现        | API-011 ~ 018                            |
| 表结构、索引、DDL 变更       | DB-001 ~ 013                             |
| Mapper / SQL / ORM           | SQL-001 ~ 007                            |
| 异常、日志、监控             | OBS-001 ~ 008                            |
| 认证授权与注入防护           | SEC-001 ~ 008                            |
| HTTP/RPC、缓存、消息         | EXT-001 ~ 007                            |
| 性能与稳定性                 | PERF-001 ~ 006                           |
| 单元测试写法                 | TEST-001 ~ 006                           |
| 测试准入与覆盖率             | TEST-007 ~ 013                           |
| 前端布局 / Token / 交互底线  | UI-001 ~ 010                             |
| 前端 UI 实现检查             | UI-010                                   |

## 文档关系

```
设计产出（RIT 需求迭代说明书 → GEN/PRD/DOMAIN/ARCH/STACK/API/DATA/QUAL/UI）
        │
        ▼
实现检查（STACK / ARCH-010+ / JAVA / SPRING / BIZ / API-011+ / DB / SQL / OBS / SEC / EXT / PERF / TEST / UI-010）
        │
        ▼
评审 / CI / 发布准入（按 P0→P1→P2 核对证据材料）
```

> **RIT 前置关系**：需求迭代说明书是项目级需求档案，先于具体功能设计建立与维护；每个功能 PRD / 概设 / 详设均须在需求迭代说明书中登记需求编号与文档路径。

### 前端 UI 参考资产关系

```
ui-design-standard.md（硬性条目 UI-001~010）
        ├── ui-structure-reference.md（布局细则）
        └── ui-spec-agent-reference.html（视觉 Demo）
```