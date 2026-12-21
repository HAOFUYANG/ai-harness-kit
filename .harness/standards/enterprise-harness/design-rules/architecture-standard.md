# 系统架构设计规范

## ARCH-001: 逻辑架构分层

| 层级       | 英文名称           | 职责                   | 典型组件                        |
| ---------- | ------------------ | ---------------------- | ------------------------------- |
| 展示层     | Presentation Layer | 显示信息，与用户交互   | Web页面、API端点                |
| 应用层     | Application Layer  | 控制应用功能，执行处理 | Controller、Application Service |
| 业务层     | Business Layer     | 包含业务逻辑和领域逻辑 | Domain Service、Manager         |
| 数据访问层 | Data Access Layer  | 封装持久化机制         | Repository、Mapper、DAO         |

微服务架构要点：独立部署、松耦合、业务能力导向。

## ARCH-002: 微服务命名规范

| 规范     | 格式            | 示例                      |
| -------- | --------------- | ------------------------- |
| 英文标识 | {Domain}Service | UserService, OrderService |
| 中文名称 | {领域}服务      | 用户服务、订单服务        |

识别维度：

| 分析维度     | 说明                           | 示例                 |
| ------------ | ------------------------------ | -------------------- |
| 功能内聚     | 将高度内聚的功能归为同一微服务 | 用户管理→UserService |
| 业务边界     | 根据业务能力边界划分           | 用户域、订单域       |
| 独立部署需求 | 是否需要独立部署               | 高频变更服务独立     |

## ARCH-003: 逻辑架构图绘制规范

使用Mermaid graph TB，subgraph分层：

```mermaid
graph TB
    subgraph 展示层
        A[Web应用]
    end
    subgraph 应用层
        B[API Gateway]
    end
    subgraph 业务层
        C[UserService]:::new
        D[OrderService]:::new
    end
    subgraph 数据层
        E[MySQL]
        F[Redis]
    end

    A --> B
    B --> C
    B --> D
    C --> E
    D --> E
    C --> F

    classDef new fill:#90EE90,stroke:#333,stroke-width:2px
```

变更标注：新增微服务使用`:::new`样式。

## ARCH-004: 微服务清单格式

| 微服务英文标识 | 中文名称 | 状态           | 所属层级 | 变更理由   |
| -------------- | -------- | -------------- | -------- | ---------- |
| {ServiceId}    | {名称}   | 新增/存量/删除 | {层级}   | {变更理由} |

逻辑架构变更概述：

| 变更类型 | 涉及微服务  | 变更理由             |
| -------- | ----------- | -------------------- |
| 新增     | UserService | 本次需求实现用户管理 |

## ARCH-005: 企业分层部署架构

| 层级         | 英文标识 | 说明                              | 示例                 |
| ------------ | -------- | --------------------------------- | -------------------- |
| 全局层       | Global   | 全局根节点                        | global               |
| 区域层       | Region   | 部署机房+区域                     | zjrgRegion           |
| 可用区层     | AZ       | Available Zone                    | AZ1、AZ2             |
| 逻辑机房层   | LDC      | Logic Data Center                 | ZJaz1-219            |
| 业务区域层   | SR       | System Region，与应用英文标识一致 | CB                   |
| 高可用集群层 | CZ       | Cluster Zone                      | GZone、NZone、RZone1 |
| 分组层       | Group    | 分组，组内微服务版本相同          | NORMAL、GRAY、VIP    |

分层架构路径：`/{region_name}/{az_name}/{ldc_name}/{sr_name}/{cz_name}/{group_name}`

CZ集群类型：

| 集群类型 | 说明           | 流量特性           |
| -------- | -------------- | ------------------ |
| GZone    | 主备集群       | 主备模式           |
| NZone    | 对等集群       | 对等模式           |
| RZone    | 定制化路由集群 | 自定义路由规则     |
| CZone    | 同城优先集群   | 优先路由向同城集群 |

## ARCH-006: 部署架构图绘制规范

用mermaid的 flowchart TB + subgraph 模拟企业分层部署架构：

正确示例：

```mermaid
flowchart TB
%% 样式定义
classDef region fill:#E8F5E9,stroke:#4CAF50,stroke-width:3px
classDef az fill:#FFF3E0,stroke:#FF9800,stroke-width:2px
classDef ldc fill:#E3F2FD,stroke:#2196F3,stroke-width:2px
classDef sr fill:#F3E5F5,stroke:#9C27B0,stroke-width:2px
classDef cz fill:#FFEBEE,stroke:#F44336,stroke-width:2px
classDef group fill:#E0E0E0,stroke:#616161,stroke-width:1px
classDef service fill:#FFFFFF,stroke:#333,stroke-width:2px
classDef db fill:#FFFDE7,stroke:#FBC02D,stroke-width:2px

%% Region层
subgraph Region["Region - zjrgRegion（张江机房）"]
    %% AZ层
    subgraph AZ1["AZ - AZ1（可用区1）"]
        %% LDC层
        subgraph LDC1["LDC - ZJaz1-219（逻辑机房）"]
            %% SR层
            subgraph SR1["SR - CB（核心业务区）"]
                %% CZ层 - NZone
                subgraph CZ1["CZ - NZone（对等集群）"]
                    %% Group层
                    subgraph Group1["Group - NORMAL（普通分组）"]
                        ConfigCenterService[ConfigCenterService]:::service
                        OtherService[OtherService]:::service
                    end
                end
                %% CZ层 - GZone
                subgraph CZ2["CZ - GZone（主备集群）"]
                    subgraph Group2["Group - MASTER"]
                        Gateway[API Gateway]:::service
                    end
                    subgraph Group3["Group - SLAVE"]
                        GatewaySlave[API Gateway Slave]:::service
                    end
                end
            end
        end
    end

    %% AZ2层
    subgraph AZ2["AZ - AZ2（可用区2）"]
        subgraph LDC2["LDC - ZJaz2-220"]
            subgraph SR2["SR - CB"]
                subgraph CZ3["CZ - NZone"]
                    subgraph Group4["Group - NORMAL"]
                        ConfigCenterService2[ConfigCenterService]:::service
                    end
                end
            end
        end
    end
end

%% 数据层
subgraph DataLayer["数据层"]
    MySQL[(MySQL主库)]:::db
    MySQLSlave[(MySQL备库)]:::db
    Redis[(Redis集群)]:::db
end

%% 外部访问
subgraph External["外部访问"]
    LB[负载均衡]
    DNS[DNS解析]
end

%% 连接关系
DNS --> LB
LB --> Gateway
LB --> GatewaySlave

Gateway --> ConfigCenterService
Gateway --> OtherService

ConfigCenterService --> MySQL
ConfigCenterService --> Redis
OtherService --> MySQL

MySQL --> MySQLSlave
ConfigCenterService -.->|跨AZ同步| ConfigCenterService2

%% 应用样式到 subgraph（修正关键点）
class Region region
class AZ1,AZ2 az
class LDC1,LDC2 ldc
class SR1,SR2 sr
class CZ1,CZ2,CZ3 cz
class Group1,Group2,Group3,Group4 group
```

部署变动说明格式：

| 变动项 | 变动类型       | 配置规格 | 变更理由 | 预期影响 |
| ------ | -------------- | -------- | -------- | -------- |
| {组件} | 新增/修改/删除 | {规格}   | {理由}   | {影响}   |

## ARCH-007: 技术栈设计规范

固定技术栈约束（不可变更，标记为"存量"）：

| 技术领域 | 固定技术    | 版本 | 说明                      |
| -------- | ----------- | ---- | ------------------------- |
| 前端框架 | Vue.js      | 3.x  | 前端统一使用Vue3          |
| 后端框架 | Spring Boot | 3.5.x（由 parent-standard Boot3 版锁定） | 后端统一 Spring Boot；Java 17 |
| 数据库   | MySQL / TDSQL | utf8mb4 | 与现网一致；字符集 utf8mb4 |
| 父 POM   | parent-standard | Boot3 版（替换 0.4.0-RELEASE） | 依赖版本统一管理 |

aPaaS 部署域后端的模块结构、ORM 选型、Feign/Redis 等组件约束见 **[技术栈规范](tech-stack-standard.md)**（STACK-001 ~ 007），以 `service-a`、`service-b`、`service-c` 为参考基线。

技术栈清单必须包含三类表格：

| 类别       | 必填字段                                  |
| ---------- | ----------------------------------------- |
| 前端技术栈 | 技术/框架、版本、用途、变更类型、变更理由 |
| 后端技术栈 | 技术/框架、版本、用途、变更类型、变更理由 |
| 仓储层技术 | 技术/组件、版本、用途、变更类型、变更理由 |

即使本次需求不涉及技术栈变更，也必须输出完整的技术栈清单。后端服务另按 STACK-006 补充对齐基线、ORM、出站依赖等字段。

## ARCH-008: 微服务名称一致性约束

逻辑架构定义的微服务名称，后续所有章节必须使用相同名称：

```
逻辑架构（定义微服务名称）
    ├─► 部署架构（使用相同名称）
    ├─► 发布API（使用相同名称）
    ├─► 订阅API（使用相同名称）
    ├─► 数据库（表归属微服务）
    ├─► 类图（类归属微服务）
    └─► 时序图（参与者归属微服务）
```

## ARCH-009: 架构不涉及判断

| 章节     | 涉及场景                         | 不涉及场景   |
| -------- | -------------------------------- | ------------ |
| 逻辑架构 | 新增/修改微服务                  | 无架构变动   |
| 部署架构 | 新增部署节点、修改部署拓扑       | 无部署变动   |
| 技术栈   | 技术组件变更（仍需输出完整清单） | 无技术栈变更 |

---

## 工程结构与分层实现检查

设计阶段完成逻辑架构后，实现阶段必须落实以下分层与模块边界。检查字段与优先级见 [README](README.md#检查使用说明)。

| 编号     | 优先级 | 检查项                                                       | 检查方法                         | 合格标准                                                     | 证据材料                             |
| -------- | ------ | ------------------------------------------------------------ | -------------------------------- | ------------------------------------------------------------ | ------------------------------------ |
| ARCH-010 | P0     | 项目必须采用清晰的分层结构，至少区分 controller、service、repository/mapper、domain/entity、dto/vo、config、common/infra 等职责边界。 | 检查包目录结构和类职责。         | 不存在 Controller 直接访问数据库、不存在 Mapper/Repository 处理业务编排、不存在 Entity 承载接口展示逻辑。 | 代码目录、类结构截图或 MR 文件列表。 |
| ARCH-011 | P0     | Controller 只负责参数接收、参数校验触发、鉴权上下文获取、调用 Service、返回结果封装。 | 抽样检查 Controller 方法。       | Controller 内不包含复杂业务判断、事务处理、SQL 拼接、跨服务编排。 | Controller 代码评审记录。            |
| ARCH-012 | P0     | Service 层必须承载业务规则、事务边界和业务编排。             | 检查业务入口方法。               | 核心业务判断集中在 Service，不分散到 Controller、Mapper、DTO 或工具类中。 | Service 代码评审记录。               |
| ARCH-013 | P1     | 公共能力必须沉淀为明确模块，例如异常处理、统一响应、鉴权上下文、审计日志、时间处理、分页模型。 | 检查重复代码和公共包。           | 同类逻辑不在多个业务模块中重复复制。                         | 公共模块代码、Review 说明。          |
| ARCH-014 | P1     | 不允许出现无边界的「大工具类」「大 Service」「大 Controller」。 | 检查单文件行数、方法数量和职责。 | 单个类职责单一；超过 800 行或方法过多时需拆分或说明原因。    | 代码统计结果、拆分说明。             |
| ARCH-015 | P1     | 跨模块调用必须通过清晰接口或应用服务完成，不允许直接访问其他模块内部 Mapper、Repository 或私有实现类。 | 检查包依赖和调用链。             | 模块之间依赖方向清晰，无循环依赖。                           | 依赖检查结果、代码评审记录。         |