# 技术栈规范

本规范提炼自 aPaaS 部署域三个参考服务的项目基线，作为设计与实现阶段的技术选型约束。新建或改造后端服务时，默认对齐本基线；确需偏离须在设计文档技术栈章节说明变更理由。

参考来源：

| ArtifactId | 定位 | 说明 |
| ---------- | ---- | ---- |
| `service-a` | aPaaS 应用部署管控平台 | 部署工单、流程编排、实例启停、执行器、制品 |
| `service-b` | 应用部署环境逻辑管理 | 应用/组件注册、部署单元、环境阶段、主机与数据库资源 |
| `service-c` | aPaaS 部署配置管理 | 配置类型与版本、部署配置、数据库脚本、批量同步 |

---

## STACK-001: 统一技术基线（不可随意变更）

| 技术领域 | 固定选型 | 版本/约束 | 说明 |
| -------- | -------- | --------- | ---- |
| 语言 | Java | 17 | 三个参考服务一致 |
| 父 POM | `org.example:parent-standard` | Boot3 版（替换 `0.4.0-RELEASE`） | 依赖与插件版本由父 POM 统一管理；`0.4.0-RELEASE` 为 Boot2 基线 |
| 后端框架 | Spring Boot | 3.5.x（由 parent-standard Boot3 版锁定） | 新项目统一 Boot3；存量 Boot2 服务维持现状，升级单独评估 |
| 服务调用 | Spring Cloud OpenFeign | — | 出站调用统一 Feign Client |
| ORM | MyBatis 或 MyBatis-Plus | 见 STACK-004 | 数据访问层标准 |
| API 文档 | Knife4j | — | 对外/联调接口文档 |
| 数据库 | MySQL | utf8mb4 | 字符集与排序规则统一 |
| 多环境配置 | `properties/` 目录分环境 | — | 环境差异只走配置，不改代码 |
| 数据库脚本 | `db/` 目录 DDL + DML | — | 结构变更版本化管理 |

设计文档 ARCH-007 技术栈清单必须以上表为「存量」基线填写；前端若涉及本域配套 UI，仍遵循 ARCH-007 中 Vue.js 3.x 约束。

**Boot3 迁移说明：** 新项目统一采用 Spring Boot 3.5.x + Jakarta EE 命名空间（`javax.*` → `jakarta.*`）；MyBatis-Plus 使用 `mybatis-plus-spring-boot3-starter`、Druid 使用 `druid-spring-boot-3-starter`、Knife4j 使用 `knife4j-openapi3-jakarta-spring-boot-starter`（4.x）。存量 Boot2 服务升级 Boot3 须单独评估：接口契约变更（`javax` 依赖迁移）、父 POM 升级、组件坐标替换（STACK-002-C 环境差异另走配置）。

---

## STACK-002: 标准多模块工程结构

aPaaS 部署域后端服务统一采用「入站 / 出站 / 业务 / 仓储 / Web」分层模块，命名可带业务前缀，但职责边界必须清晰：

```
{service}/
├── common/              # 公共层：常量、枚举、异常、工具、基类、统一返回体、缓存封装
├── inbound/             # 入站接口层：外部系统回调/推送入口
├── outbound/            # 出站接口层：Feign 客户端与外部调用配置（含 SSL 等）
├── service/             # 业务逻辑层：Service、DTO/VO、Convert、领域编排
├── repository/          # 数据访问层
│   ├── repository-abstract/      # Entity + Repository 接口（抽象）
│   └── repository-*-impl/        # MyBatis / MyBatis-Plus 实现 + Mapper
├── web/                 # Web 启动层：启动类、Controller、全局配置
├── db/                  # 数据库脚本：DDL + DML
└── properties/          # 多环境配置（dev/sit/uat/prod 及各类专有环境）
```

`service-a` 使用带业务前缀的等价结构（如 `service-a-common`、`service-a-inbound`、`service-a-repository-mybatis-impl`），职责映射相同。

| 编号 | 优先级 | 检查项 | 合格标准 |
| ---- | ------ | ------ | -------- |
| STACK-002-A | P0 | 必须区分 inbound / outbound / service / repository / web（或等价前缀命名） | 不存在 Controller 直接访问外部 HTTP，不存在 Feign 客户端散落在业务包无边界 |
| STACK-002-B | P0 | repository 必须抽象接口与实现分离 | 业务层依赖 Repository 接口，不依赖 Mapper 实现类 |
| STACK-002-C | P0 | 环境差异仅存在于 `properties/`（或等价配置中心），禁止用分支/注释适配环境 | 各环境配置可对照，无环境专用业务代码 |
| STACK-002-D | P1 | DDL/DML 归属 `db/` 并随版本演进 | 表结构变更可追溯 |

---

## STACK-003: 参考服务坐标与定位

设计「逻辑架构 / 订阅 API」时，本域存量服务按下表识别，名称与归属保持一致：

| ArtifactId | GroupId | 典型版本线 | 定位一句话 |
| ---------- | ------- | ---------- | ---------- |
| `service-a` | `org.example.apaas.deploy` | `3.1.0` / `release/3.2.0` | 部署管控：工单、流程、实例、执行器、制品 |
| `service-b` | `org.example.apaas.deploy` | `3.1.0-SNAPSHOT` / `release/3.2.0` | 环境逻辑：应用/组件、部署单元、Stage/AZ/主机/DB |
| `service-c` | `org.example.apaas.configuration` | `3.1.0` / `release/3.2.0` | 配置管理：配置类型/版本、部署配置、库脚本、批量同步 |

跨服务调用方向（存量集成关系，新增依赖须在订阅 API 章节登记）：

```
service-c ──Feign──► service-b
service-b ──Feign──► service-e / DevOps / service-a / 配置版本等
service-a ──Feign──► 部署执行器 / 蓝鲸制品库 / 配置中心
```

---

## STACK-004: ORM 与数据访问选型

| 服务 | ORM | 说明 |
| ---- | --- | ---- |
| `service-a` | MyBatis | `service-a-repository-mybatis-impl` |
| `service-b` | MyBatis-Plus | 仓储实现 + Mapper XML，含分页 |
| `service-c` | MyBatis-Plus | 同上；连接池使用 Druid |

约束：

| 编号 | 优先级 | 检查项 | 合格标准 |
| ---- | ------ | ------ | -------- |
| STACK-004-A | P0 | 同一服务内 ORM 栈唯一，不混用两套风格随意拼装 | 新增 Mapper/Repository 遵循该服务既有实现模块 |
| STACK-004-B | P0 | 新服务优先 MyBatis-Plus（与 service-b / service-c 一致）；若并入 service-a 则跟随 MyBatis | 选型在技术栈清单中写明 |
| STACK-004-C | P1 | 分页、批量、动态 SQL 能力与所选 ORM 配套使用 | 不在业务层手写不可维护的拼接查询 |

---

## STACK-005: 常用组件清单（按需引入）

以下组件在参考服务中已验证，按场景选用，禁止引入功能重复的替代库而不说明理由：

| 组件 | 用途 | 出现于 |
| ---- | ---- | ------ |
| Knife4j | API 文档 | 全部（Boot3 用 4.x jakarta starter） |
| OpenFeign | 服务间调用 | 全部 |
| Redis（StringRedisTemplate 等） | 缓存、Pub/Sub、分布式锁、端口/JMX 事件 | service-b、service-c |
| EasyExcel | Excel 导入导出 | service-b、service-c |
| Druid | 数据源连接池 | service-c |
| auth-sdk | 认证鉴权 | service-b |
| Hutool / commons-lang3 | 通用工具 | service-c / 多服务 |
| AES 加密 | 敏感配置加密 | service-b |
| WebSocket | 实时通道（按需） | service-b |
| Scheduling | 定时任务 | service-c、service-a |

| 编号 | 优先级 | 检查项 | 合格标准 |
| ---- | ------ | ------ | -------- |
| STACK-005-A | P0 | Redis Key / 通道命名带业务命名空间，禁止无前缀裸 key | 参考 `service:port:{deployUnitId}:{ip}`、`service:config:version:change:channel` 等形式 |
| STACK-005-B | P0 | Feign 调用必须配置超时；HTTPS 场景使用明确 SSL 配置（如 service-c 的 IgnoreHttps 配置类） | 无无限等待；SSL 策略可审计 |
| STACK-005-C | P1 | Pub/Sub 失败须有降级（如 REST 回写端口信息） | 事件丢失可补偿 |

---

## STACK-006: 技术栈设计产出格式

在设计文档 §5 技术栈变更中，除 ARCH-007 三类表格外，后端服务还需补充：

| 属性 | 必填 | 示例 |
| ---- | ---- | ---- |
| 对齐基线服务 | 是 | 对齐 `service-b` 模块结构 + MyBatis-Plus |
| Java / 父 POM | 是 | Java 17 / parent-standard（Boot3 版） |
| ORM | 是 | MyBatis-Plus |
| 缓存 / 消息 | 按需 | Redis 端口缓存 + Pub/Sub |
| 出站依赖（Feign） | 有则填 | `ServiceBFeignClient` → service-b |
| 偏离基线说明 | 有偏离则填 | 为何不用 MyBatis-Plus |

即使本次无技术栈变更，仍须输出完整存量清单（与 ARCH-007 一致）。

---

## STACK-007: 不涉及判断

| 场景 | 处理 |
| ---- | ---- |
| 纯配置/文案变更，无新组件 | 输出完整存量技术栈清单，变更类型标「存量」 |
| 仅新增业务 API，技术栈不变 | 同上，并确认模块仍落在 STACK-002 边界内 |
| 新增中间件或替换 ORM/连接池 | 必须写变更理由，并评估对三个参考服务一致性的影响 |
