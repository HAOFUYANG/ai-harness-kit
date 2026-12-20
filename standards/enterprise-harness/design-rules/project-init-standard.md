# 项目初始化规范

> 本规范定义后端微服务工程从零创建时的标准骨架：模块划分、依赖方向、包结构、命名、配置、Git 与测试基线。**所有新项目初始化必须遵循本规范**；已运行的存量工程若与本规范存在出入，保持存量一致，新模块对齐本规范。
>
> 参考基线：`service-c`（3.1.0-RELEASE）+ [技术栈规范](tech-stack-standard.md)（STACK-001~007）+ [系统架构设计规范](architecture-standard.md)（ARCH-001~015）+ [需求迭代说明书编写规范](requirement-iteration-standard.md)（RIT-001~008）。
>
> **技术基线（Spring Boot 3）：** Spring Boot 3.5.x（Spring Framework 6.2）+ Java 17 + MyBatis-Plus（boot3 starter）+ MySQL(Druid boot3) + Redis + Spring Cloud OpenFeign + Knife4j 4.x（jakarta）+ EasyExcel 4.x + Hutool + Actuator。**命名空间统一使用 Jakarta EE（`javax.*` → `jakarta.*`）。**

---

## INIT-001: 初始化前置（设计文档路径铁律）

工程脚手架搭建前，必须先完成：

1. 在 `docs/` 目录建立并维护 `需求迭代说明书.md`（RIT-001~008），登记首个需求编号 `RQ-001`，保证"先有档案、后有设计"。
2. 与用户确认需求编码、应用编码等特殊标识（铁律4），禁止自行推断。
3. 明确工程坐标与命名：
   - 业务前缀 `{app}`（如 `configuration`）
   - 根包 `org.example.apaas.{domain}`（如 `org.example.apaas.configuration`）
   - GroupId `org.example`，artifactId 见 INIT-004
4. 确认 Spring Boot 基线为 **3.5.x** 及配套 Boot3 组件版本（INIT-005），禁止沿用 Boot2 组件坐标（如 `javax` 系依赖、boot2 starter）。

## INIT-002: 模块结构（STACK-002 落实）

采用「入站 / 出站 / 业务 / 仓储 / Web」多模块分层。项目共 6 个顶层模块 + 2 个仓库子模块：

| 模块                        | artifactId                          | packaging | 职责                                                 |
| --------------------------- | ----------------------------------- | --------- | ---------------------------------------------------- |
| common                      | `{app}-common`                      | jar       | 公共基础：实体基类、枚举、异常、工具类、统一返回结果 |
| repository                  | `{app}-repository`                  | pom       | 仓库层聚合父模块                                     |
| ↳ repository-abstract       | `{app}-repository-abstract`         | jar       | 实体定义（Entity）                                   |
| ↳ repository-mybatis-impl   | `{app}-repository-mybatis-impl`     | jar       | MyBatis-Plus Mapper 接口 + XML 映射                  |
| outbound                    | `{app}-outbound`                    | jar       | 外部服务调用（Feign Client）                         |
| service                     | `{app}-service`                     | jar       | 业务逻辑层                                           |
| inbound                     | `{app}-inbound`                     | jar       | 内部 API 入口（Controller）                          |
| web                         | `{app}-web`                         | jar       | Spring Boot 启动入口 + 主 Controller + 配置 Bean     |

根目录配套目录：`db/`（数据库脚本）、`properties/`（外部多环境配置）。

> 存量服务使用带业务前缀的等价结构（如 `service-a-common`、`service-a-repository-mybatis-impl`），职责映射相同（STACK-002）。

## INIT-003: 模块依赖关系（单向流转）

```
{app}-web (启动模块)
    ├── {app}-inbound
    │       ├── {app}-service
    │       │       ├── {app}-outbound
    │       │       ├── {app}-common
    │       │       ├── {app}-repository-abstract
    │       │       └── {app}-repository-mybatis-impl
    │       └── {app}-repository-mybatis-impl
    ├── {app}-outbound
    ├── {app}-service
    └── {app}-repository-mybatis-impl

{app}-repository (聚合父模块)
    ├── {app}-repository-abstract        → {app}-common
    └── {app}-repository-mybatis-impl    → repository-abstract, common
```

**依赖流向（简化）：**

```
web → inbound → service → outbound → common
                 service → repository-abstract → common
                 service → repository-mybatis-impl → repository-abstract → common
```

**核心原则：** 依赖严格单向流转，禁止循环依赖，禁止跨层直接调用（ARCH-015）。

| 编号 | 优先级 | 检查项 | 合格标准 |
| ---- | ------ | ------ | -------- |
| INIT-003-A | P0 | 模块边界 inbound / outbound / service / repository / web 职责清晰 | 不存在 Controller 直接访问外部 HTTP；不存在 Feign 客户端散落在业务包无边界（STACK-002-A） |
| INIT-003-B | P0 | repository 抽象接口与实现分离 | 业务层依赖 Repository 接口，不依赖 Mapper 实现类（STACK-002-B） |
| INIT-003-C | P0 | 跨模块调用通过清晰接口，不访问其他模块内部 Mapper/私有实现 | 无循环依赖，依赖方向清晰（ARCH-015） |

## INIT-004: 坐标与版本管理

- GroupId：`org.example`
- 根 POM 通过 `dependencyManagement` 统一管理所有内部模块版本
- 内部模块版本通过属性统一控制，如 `${app.version}`，参考当前值 `3.1.0-RELEASE`
- 第三方依赖版本（knife4j、hutool、commons-beanutils 等）在根 POM 的 `dependencyManagement` 中声明

根 POM modules 声明顺序（示例）：

```xml
<modules>
    <module>{app}-repository</module>
    <module>{app}-service</module>
    <module>{app}-web</module>
    <module>{app}-common</module>
    <module>{app}-outbound</module>
    <module>{app}-inbound</module>
</modules>
```

## INIT-005: 父 POM 与打包规范

父 POM 使用企业标准父 POM（STACK-001）。**Boot3 项目必须继承支持 Spring Boot 3.5 的 `parent-standard` 版本**（`0.4.0-RELEASE` 为 Boot2 基线，禁止沿用）：

```xml
<parent>
    <groupId>org.example</groupId>
    <artifactId>parent-standard</artifactId>
    <version>{parent-standard-boot3-version}</version>
</parent>
```

> `{parent-standard-boot3-version}` 以企业内部发布的支持 Spring Boot 3.5 的父 POM 版本号替换，初始化时向用户确认后写入。

- Java 版本 17（STACK-001，Spring Boot 3 最低要求）
- **仅 `{app}-web`** 包含 `spring-boot-maven-plugin`，构建可执行 JAR
- 其余模块均为普通 `jar` 或 `pom`（聚合模块）打包
- `{app}-repository` 为 `pom` 聚合模块，下辖 `abstract` 与 `mybatis-impl` 两个子模块
- Maven 编译必须使用内部统一私服

### Boot3 组件版本基线

| 组件            | Boot3 坐标                                           | 版本基线  | 说明                                                    |
| --------------- | ---------------------------------------------------- | --------- | ------------------------------------------------------- |
| Spring Boot     | `spring-boot-starter-*`                              | 3.5.x     | 由 parent-standard（Boot3）锁定                         |
| MyBatis-Plus    | `mybatis-plus-spring-boot3-starter`                  | 3.5.x     | **必须用 boot3 starter**，禁用 `mybatis-plus-boot-starter` |
| Druid           | `druid-spring-boot-3-starter`                        | 1.2.x     | 数据源连接池（配合 Boot3）                              |
| Knife4j         | `knife4j-openapi3-jakarta-spring-boot-starter`       | 4.x       | OpenAPI 3，jakarta 命名空间                             |
| EasyExcel       | `easyexcel`                                          | 4.x       | Excel 导入导出（Boot3 兼容线）                          |
| Hutool          | `hutool-all`                                         | 5.8.x     | 通用工具                                                |
| Spring Cloud    | `spring-cloud-starter-openfeign`                     | 由父 POM  | 出站服务调用统一 Feign                                  |
| 认证鉴权        | `auth-sdk`                                           | 按需      | 环境逻辑服务等使用                                      |

## INIT-006: 包结构规范

根包：`org.example.apaas.{domain}`（示例 `org.example.apaas.configuration`）

### common

```
org.example.apaas.{domain}.common
├── constant/          # 常量定义       命名：*Constant, *Constants
├── entity/            # 基础实体       命名：Base*, LogicDeletedBaseEntity
├── enums/             # 枚举           命名：*Enums, *Status
├── exception/         # 异常与统一结果  命名：*RuntimeException, *ResultCode
├── listener/          # 事件监听器     命名：*Listener
├── repository/        # 基础仓库接口   命名：BaseRepository
├── result/            # 统一返回       命名：Result, BaseResultCode, SystemResultCode
├── service/           # 基础行为接口   命名：Behavior
├── utils/             # 工具类         命名：*Utils, *Util, *Worker
│   └── redis/         # Redis 相关    命名：RedisCacheManager, *Event, *Info
└── web/               # Web 基础类     命名：AbstractResponseBody, Page*, ResponseBody
```

### repository-abstract

```
org.example.apaas.{domain}.entity
└── *Entity.java      # 实体类（统一以 Entity 后缀结尾）
```

### repository-mybatis-impl

```
org.example.apaas.{domain}.repository
├── config/            # MyBatis 配置处理器  命名：*Handler, *Config
└── mapper/            # Mapper 接口         命名：*Mapper
```

Mapper XML 位置：`src/main/resources/mapper/*Mapper.xml`

### outbound

```
org.example.apaas.{domain}.outbound
├── configuration/     # Feign 配置类        命名：*Configuration, *Config
├── request/           # 请求 DTO            命名：*Request, *RequestDTO
├── response/          # 响应 DTO            命名：*Response
└── service/           # 外部服务接口与实现
    ├── *Server.java            # 接口   命名：*Server
    └── impl/
        ├── *FeignClient.java        # Feign 声明  命名：*FeignClient
        └── *ServerImpl.java         # 实现        命名：*ServerImpl
```

### service

```
org.example.apaas.{domain}.{业务域}
├── convert/           # 对象转换器         命名：To*Converter
├── dto/               # 数据传输对象       命名：*DTO
│   └── v{version}/    # 版本化 DTO         命名：*V{version}DTO
├── interceptor/       # 拦截器             命名：*Interceptor
│   └── advice/        # 请求体增强         命名：*Advice
├── scheduled/         # 定时任务           命名：*Scheduled
├── service/           # 业务接口与实现
│   ├── *Service.java              # 接口   命名：*Service
│   └── impl/
│       └── *ServiceImpl.java      # 实现   命名：*ServiceImpl
├── utils/             # 工具类             命名：*Utils
└── vo/                # 视图对象           命名：*VO
    └── v{version}/    # 版本化 VO          命名：*V{version}VO, *ReqVO, *RespVO
```

### inbound

```
org.example.apaas.{domain}.inbound
└── controller/        # 内部 API 控制器    命名：*Controller
```

### web

```
org.example.apaas.{domain}
├── {App}Application.java    # 启动类
├── configuration/     # Spring 配置 Bean   命名：*Config, *Configuration
└── controller/        # 主 API 控制器      命名：*Controller
```

## INIT-007: 命名规范汇总

| 类型           | 命名规则                     | 示例                                          |
| -------------- | ---------------------------- | --------------------------------------------- |
| 实体类         | `*Entity`                    | ConfigVersionEntity                           |
| DTO            | `*DTO`                       | ConfigurationDeployDTO                        |
| VO（视图对象） | `*VO`                        | ConfigVersionVO                               |
| 请求对象       | `*Request` / `*ReqVO`        | DeployUnitQueryRequest                        |
| 响应对象       | `*Response` / `*RespVO`      | StageForConfigurationResponse                 |
| Mapper 接口    | `*Mapper`                    | ConfigVersionV3Mapper                         |
| Service 接口   | `*Service`                   | ConfigurationService                          |
| Service 实现   | `*ServiceImpl`               | ConfigurationServiceImpl                      |
| Controller     | `*Controller`                | ConfigTypeController                          |
| 外部服务接口   | `*Server`                    | ServiceBServer                                |
| Feign Client   | `*FeignClient`               | ServiceBFeignClient                           |
| 转换器         | `To*Converter`               | ToConfigVersionRespVOConverter                |
| 枚举           | `*Enums` / `*Status`         | AuditStatusEnums, DatabaseStatus              |
| 常量           | `*Constant` / `*Constants`   | CommonConstant, RedisEventConstants           |
| 工具类         | `*Utils` / `*Util`           | AESUtils, BeanConvertor                       |
| 配置类         | `*Config` / `*Configuration` | MybatisPlusConfig, CustomSwaggerConfiguration |
| 定时任务       | `*Scheduled`                 | BatchUpdateScheduled                          |
| 基础类         | `Base*`                      | BaseEntity, BaseResultCode                    |

> 对象转换必须使用 MapStruct（JAVA-002），禁止 BeanUtils 拷贝；VO/DTO 后缀统一使用大写（`*VO` / `*DTO`）。
>
> **Jakarta 命名空间（Boot3）：** 全部使用 `jakarta.*`（`jakarta.servlet`、`jakarta.validation`、`jakarta.annotation`），禁止 import `javax.*`。校验注解 `@Valid` / `@NotBlank` / `@NotNull` 等均从 `jakarta.validation` 引入。

## INIT-008: 配置规范

### 配置文件格式与位置

- **格式：** 统一使用 `.properties`（不使用 YAML）
- **位置：** 外部环境配置存放于 `properties/application-{env}.properties`
- **模块内配置：** 各模块 `src/main/resources/application.properties` 仅作占位，不写入实际配置
- 环境差异只走配置，禁止用分支/注释适配环境（STACK-002-C）

### 环境 Profile

| Profile | 文件                          | 用途                                 |
| ------- | ----------------------------- | ------------------------------------ |
| dev     | application-dev.properties    | 开发环境                             |
| newdev  | application-newdev.properties | 新开发环境（独立库）                 |
| sit     | application-sit.properties    | 系统集成测试                         |
| uat     | application-uat.properties    | 用户验收测试                         |
| prod    | application-prod.properties   | 生产环境                             |
| bdyl    | application-bdyl.properties   | BDYL 部署区域                        |
| hlyl    | application-hlyl.properties   | HLYL 部署区域                        |
| tcyl    | application-tcyl.properties   | TCYL 部署区域                        |

### 公共配置项模板（所有环境均存在）

```properties
# 应用
server.port = {port}
server.servlet.context-path = /
spring.application.name = {app-name}

# 数据源（Druid + 密码加密）
spring.datasource.url = jdbc:mysql://{host}:{port}/{database}?useUnicode=true&useSSL=false&characterEncoding=utf-8&connectTimeout=5000&socketTimeout=600008&autoReconnect=true
spring.datasource.username = {username}
spring.datasource.password = {encrypted_password}
spring.datasource.type = com.alibaba.druid.pool.DruidDataSource
spring.datasource.driverClassName = com.mysql.cj.jdbc.Driver

# Druid 连接池
spring.datasource.druid.initial-size = 5
spring.datasource.druid.max-active = 40
spring.datasource.druid.min-idle = 5
spring.datasource.druid.max-wait = 60000
spring.datasource.druid.keep-alive = true
spring.datasource.druid.validation-query-timeout = 3
spring.datasource.druid.validation-query = SELECT 1
spring.datasource.druid.default-auto-commit = true
spring.datasource.druid.pool-prepared-statements = true
spring.datasource.druid.break-after-acquire-failure = true
spring.datasource.druid.connection-error-retry-attempts = 5
spring.datasource.druid.max-pool-prepared-statement-per-connection-size = 40
spring.datasource.druid.time-between-eviction-runs-millis = 10000
spring.datasource.druid.min-evictable-idle-time-millis = 300000
spring.datasource.druid.test-while-idle = true

# Druid 密码解密
spring.datasource.druid.filters = config
spring.datasource.druid.connect-properties.config.decrypt = true
spring.datasource.druid.connect-properties.config.decrypt.key = {public_key}

# MyBatis
mybatis.mapper-locations = classpath:/mapper/*Mapper.xml

# 日志
logging.config = classpath:logback-spring.xml
```

### 密码加密规范

数据源密码使用 Druid Config Filter + RSA 公钥加密：

- `spring.datasource.druid.filters = config` 启用 config 过滤器
- `spring.datasource.druid.connect-properties.config.decrypt = true` 开启自动解密
- 密码值以 RSA 加密后的 Base64 字符串形式存储

### Redis / Feign 基线（STACK-005）

| 编号 | 优先级 | 检查项 | 合格标准 |
| ---- | ------ | ------ | -------- |
| INIT-008-A | P0 | Redis Key / 通道命名带业务命名空间，禁止无前缀裸 key | 参考 `service:port:{deployUnitId}:{ip}`、`service:config:version:change:channel` |
| INIT-008-B | P0 | Feign 调用必须配置超时；HTTPS 场景使用明确 SSL 配置 | 无无限等待；SSL 策略可审计 |

## INIT-009: 启动类模板

```java
@SpringBootApplication
@ComponentScan(basePackages = "org.example.apaas.{domain}.*")
@MapperScan({"org.example.apaas.{domain}.repository",
              "org.example.apaas.{domain}.common.engine"})
@EnableFeignClients(basePackages = {"org.example.apaas.{domain}.*"})
@EnableScheduling
public class {App}Application { ... }
```

- `@ComponentScan`：扫描全项目包
- `@MapperScan`：指定 MyBatis Mapper 接口所在包
- `@EnableFeignClients`：启用 Feign 客户端扫描
- `@EnableScheduling`：启用定时任务

## INIT-010: 数据库脚本目录

脚本存放于 `db/` 目录：

| 文件              | 用途                   |
| ----------------- | ---------------------- |
| env-DDL.sql       | 建表语句               |
| env-DML.sql       | 初始数据               |
| env-incre-DDL.sql | 增量 DDL（表结构变更） |
| env-incre-DML.sql | 增量 DML（数据变更）   |
| env-new-DDL.sql   | 新增表结构             |

约束：DDL/DML 归属 `db/` 并随版本演进，表结构变更可追溯（STACK-002-D）；禁止 `SELECT *`，明确列出所需字段（DB-008）。

## INIT-011: 日志与 API 文档

- **日志配置：** `logback-spring.xml` 位于 `{app}-web/src/main/resources/`，支持控制台 + 滚动文件输出（50MB 单文件上限，180 天保留）
- **API 文档：** 使用 Knife4j 4.x（OpenAPI 3，jakarta starter），配置类为 `CustomSwaggerConfiguration`，位于 `{app}-web` 的 configuration 包
- **健康检查：** 引入 Actuator，sit / uat / bdyl / tcyl 环境按需暴露端点

## INIT-012: Git 规范

### 分支命名

| 分支类型 | 命名格式                | 示例                 |
| -------- | ----------------------- | -------------------- |
| 功能分支 | `feat-{需求编号}`       | feat-X20220819000023 |
| 版本分支 | `release-{日期}-{序号}` | release-20260805-01  |
| 主干分支 | `master`                | master               |
| 修复分支 | `hotfix-{日期}-{序号}`  | hotfix-20260805-01   |

### Tag 命名

| 类型         | 格式                                                   |
| ------------ | ------------------------------------------------------ |
| 开发基线     | `dev_{release分支名}_{时间戳yyyyMMddhhmm}`             |
| 测试基线     | `test_{release分支名}_{构建号}_{制品版本号}_{时间戳}`  |
| 缺陷修复基线 | `fix_{release分支名}_{时间戳}`                         |
| 生产基线     | `prod_{release分支名}_{制品版本号}_{时间戳}`           |

### Commit 格式

| 类型     | 格式                                | 示例                                      |
| -------- | ----------------------------------- | ----------------------------------------- |
| 新需求   | `feat:{需求编号}:{作者ID} 描述`     | feat:X20220819000023:149611 新开发XXX功能 |
| 缺陷修复 | `fix:{类型}#{缺陷ID}:{作者ID} 描述` | fix:pi#bug123:149612 修复了XXX性能缺陷    |

缺陷类型：功能(fun)、性能(pi)、安全(sec)

## INIT-013: 测试基线

- 单元测试使用 JUnit5 + Mockito（TEST-001~006）
- 测试仅存在于 `{app}-service/src/test/java/`，覆盖 Converter 和 Service 实现
- 业务代码（Service、Controller、Converter）必须编写对应单元测试，分支覆盖率 ≥ 70%（铁律5，TEST-007~013）
- 门禁校验：`mvn test` 生成 JaCoCo 报告后执行 `harness/gates/code-review/check_jacoco_coverage`，报告路径 `target/site/jacoco/jacoco.xml`

## INIT-014: 初始化验收清单

脚手架完成后，对照下列清单逐项核对，全部通过方可进入需求开发：

| #    | 校验项                     | 通过标准                                                     |
| ---- | -------------------------- | ------------------------------------------------------------ |
| 1    | 需求档案                   | `docs/需求迭代说明书.md` 存在，登记 RQ-001                    |
| 2    | 模块划分                   | 6 顶层模块 + repository 聚合父模块 + 2 仓库子模块齐全（INIT-002） |
| 3    | 依赖方向                   | web → inbound → service → outbound/common/repository，无循环依赖（INIT-003） |
| 4    | 仓储分离                   | repository-abstract 与 repository-mybatis-impl 分离，业务层依赖 Repository 接口（STACK-002-B） |
| 5    | 根 POM                     | 继承支持 Boot3 的 `parent-standard`，版本由 dependencyManagement 统一管理（INIT-005） |
| 6    | 打包                       | 仅 `{app}-web` 含 spring-boot-maven-plugin（INIT-005） |
| 7    | 包结构                     | 各模块包结构符合 INIT-006，命名符合 INIT-007 |
| 8    | 配置                       | properties 分环境（INIT-008），无环境专用业务代码（STACK-002-C） |
| 9    | 密码加密                   | Druid config filter + RSA 解密已配置（INIT-008） |
| 10   | 启动类                     | @SpringBootApplication + @ComponentScan + @MapperScan + @EnableFeignClients + @EnableScheduling（INIT-009） |
| 11   | 数据库脚本                 | `db/` 目录含 env-DDL.sql / env-DML.sql 等（INIT-010） |
| 12   | 日志与文档                 | logback-spring.xml + Knife4j 配置存在（INIT-011） |
| 13   | Git 基线                   | 仓库已建，master 分支存在，分支/Tag/Commit 格式明确（INIT-012） |
| 14   | 测试骨架                   | `{app}-service/src/test/java` 存在，单测框架就绪（INIT-013） |
| 15   | Boot3 适配                 | Spring Boot 3.5.x；使用 Boot3 starter（mybatis-plus-spring-boot3-starter / druid-spring-boot-3-starter / knife4j jakarta）；无 `javax.*` 引入（INIT-005 / INIT-007） |

### 自检时机

每次新建项目工程、新增子模块或调整模块边界后，对照上述清单逐项核对；存在任一未通过项时不得进入设计或开发阶段。
