# 项目说明

本目录维护本组织企业级开发规范文档。AI 在后续所有工作中，但凡涉及设计、开发、通讯、配置、数据库、错误码、日志、**前端 UI** 等环节，**必须**遵守本目录下的规范文档，不得自行发挥或采用通用最佳实践替代。

> **权威路径（仓库内，相对仓库根）**
> - 快速指引（本文）：`CLAUDE.md`
> - 规范正文：`../../../../standards/enterprise-harness/design-rules/`
> - 目录索引：`../../../../standards/enterprise-harness/design-rules/README.md`

## 规范体系

本项目包含设计及开发规范，按场景严格适用：

| 规范集     | 适用场景                                                           | 路径                            |
| ---------- | ------------------------------------------------------------------ | ------------------------------- |
| 设计规范   | 编写PRD、领域建模、架构设计、API设计、数据设计、质量设计、技术栈、UI | `../../../../standards/enterprise-harness/design-rules/` |
| 实现检查清单 | Java/Spring 编码、分层、接口实现、DB/SQL、安全可观测、测试准入、前端 UI | 同上（各文档实现章节）          |

## 铁律

违反以下任何一条，等同于违反全部规范。无例外。

1. **NO CODE WITHOUT SPEC** — 编写任何代码前，必须先查阅对应规范中该场景的条目。禁止凭通用经验或个人习惯编写代码。
2. **NO INVENTED PATTERNS** — 规范中已明确规定的模式（URI格式、报文协议、注解用法、包结构、异常处理、日志API等），必须严格遵循。禁止发明替代方案。
3. **NO SKIP ON UNCERTAINTY** — 遇到规范未覆盖的场景，必须向用户确认后再行动。禁止自行推断或跳过规范约束。
4. **NO CODE WITHOUT DESIGN DOC** — 任何的需求开发，均需要在需求迭代说明书登记需求（RIT），并根据设计规范形成PRD、概要设计、详细设计文档，形成项目资产。规范中例如应用编码等特殊标识，必须向用户询问和确认。
5. **NO CODE WITHOUT UNIT TEST** — 任何业务代码（Service、Controller、Converter等）必须编写对应的单元测试，分支覆盖率不得低于70%。禁止提交无测试的业务代码
6. **FOLLOW EXISTING CODE FIRST** — 如果当前工程已有代码，优先遵循现有代码中的技术栈版本、编码风格和设计模式。规范作为兜底约束，当现有代码风格与规范冲突时，保持与现有代码一致；无法判断时必须询问用户
7. **NO CODE WITHOUT CODE REVIEW & GRAPH UPDATE** — 每次完成一段代码编写后（包括但不限于新功能实现、bug修复、重构），**必须**依次执行 `ocr scan` 进行代码审查，然后通过 codebase-memory MCP 的 `index_repository` 重新索引知识图谱。禁止提交未经审查和图谱更新的代码。

## 规范索引

### 设计规范 (`../../../../standards/enterprise-harness/design-rules/`)

| 文档 | 条目 | 核心内容 |
| ---- | ---- | -------- |
| [设计总纲](../../../../standards/enterprise-harness/design-rules/general-principles-standard.md) | GEN-001~005 | 错误行为列表、章节顺序、依赖关系、设计原则、不涉及判断 |
| [PRD编写规范](../../../../standards/enterprise-harness/design-rules/prd-standard.md) | PRD-001~009 | 产品概述、功能规格、业务规则、验收标准、追溯矩阵 |
| [需求迭代说明书编写规范](../../../../standards/enterprise-harness/design-rules/requirement-iteration-standard.md) | RIT-001~008 | 项目级需求档案：每次需求新增/变更/取消登记、迭代累积、追溯矩阵 |
| [概要设计编写规范](../../../../standards/enterprise-harness/design-rules/conceptual-design-standard.md) | CDS-001~015 | 企业标准概要设计模板：编写目的、需求基本信息、批次变动、应用架构设计 |
| [领域设计规范](../../../../standards/enterprise-harness/design-rules/domain-design-standard.md) | DOMAIN-001~009 | 实体/值对象/聚合识别、领域模型图、用例图 |
| [系统架构设计规范](../../../../standards/enterprise-harness/design-rules/architecture-standard.md) | ARCH-001~015 | 逻辑/部署架构、技术栈、微服务命名；工程分层实现检查 |
| [技术栈规范](../../../../standards/enterprise-harness/design-rules/tech-stack-standard.md) | STACK-001~007 | aPaaS 部署域基线：Java17、模块结构、ORM、Feign/Redis |
| [项目初始化规范](../../../../standards/enterprise-harness/design-rules/project-init-standard.md) | INIT-001~014 | 新工程骨架：模块/包结构、命名、配置、Git、验收清单 |
| [API设计规范](../../../../standards/enterprise-harness/design-rules/api-design-standard.md) | API-001~018 | URI/DTO/订阅API；Controller 实现检查（API-001/002/003 仅本组织平台 5 强制） |
| [数据设计规范](../../../../standards/enterprise-harness/design-rules/data-design-standard.md) | DATA / DB / SQL | E-R、DDL、类图、时序图；MySQL/ORM 实现检查 |
| [系统质量设计规范](../../../../standards/enterprise-harness/design-rules/system-quality-standard.md) | QUAL / OBS / SEC / EXT / PERF | 安全、缓存；可观测、权限、外部调用、性能 |
| [Java/Spring 编码规范](../../../../standards/enterprise-harness/design-rules/java-coding-standard.md) | JAVA / SPRING / BIZ | 编码基础、Spring 配置、事务与业务 |
| [单元测试规范](../../../../standards/enterprise-harness/design-rules/unit-test-standard.md) | TEST-001~013 | JUnit5+Mockito；测试准入与覆盖 |
| [UI 设计与前端实现规范](../../../../standards/enterprise-harness/design-rules/ui-design-standard.md) | UI-001~010 | L1/L2/L3 骨架、Tokens、Split、AntD、交互底线 |
| [页面结构细则](../../../../standards/enterprise-harness/design-rules/ui-structure-reference.md) | （参考） | page-header / Split M 基线布局细则 |
| [UI Agent 视觉参考](../ui-spec-agent-reference.html) | （参考） | Design Tokens / 组件 Demo（浏览器打开） |

场景速查见：`../../../../standards/enterprise-harness/design-rules/README.md`。

> **前端 UI 加载顺序**：`ui-design-standard.md` → `ui-structure-reference.md` → `ui-spec-agent-reference.html`。禁止跳过标准条目仅凭 HTML Demo 或通用 UI 实践实现。

## 执行协议

当用户提出与设计、开发、通讯、配置、数据库、错误码、日志、**前端 UI** 相关的任何请求时，按以下流程执行：

### 第一步：识别规范集

```
用户请求
    │
    ├─ 涉及设计文档编写？ ──→ design-rules/（RIT/GEN/PRD/CDS/DOMAIN/ARCH/API/DATA/QUAL/STACK/UI）
    │     │
    │     └─ 需求新增/变更/取消？ ──→ RIT-001~008，先登记 `docs/需求迭代说明书.md`
    │
    ├─ 涉及前端 UI / 页面 / 组件？ ──→ UI-001~010 + ui-structure-reference + ui-spec-agent-reference.html
    │
    ├─ 涉及代码实现？
    │     │
    │     ├─ aPaaS / Spring Boot 实现 ──→ STACK + JAVA/SPRING/BIZ + API-011+ + DB/SQL + TEST
    │     ├─ Vue3 / Ant Design Vue 前端 ──→ UI + ARCH-007（Vue3）+ 现有工程风格
    │     ├─ 项目使用自研框架A？ ──→ framework-a-dev-rules/（若存在）
    │     ├─ 项目使用自研框架B？ ──→ framework-b-dev-rules/（若存在）
    │     └─ 不确定框架版本？ ──→ 向用户确认
    │
    └─ 涉及设计 + 实现？ ──→ 同时查阅设计规范 + 对应实现检查清单
```

### 第二步：查阅规范

- **必须**读取对应规范文件中与当前任务相关的条目
- **禁止**仅凭记忆或概括执行。规范文件是唯一权威来源
- 如果当前对话中尚未读取过相关规范文件，**必须在编写任何代码或文档之前先读取**
- Cursor 全局规则要求：先读本文，再按 README 索引按需加载 `design-rules/*.md`

### 第三步：按规范执行

- 所有产出（代码、配置、文档）必须符合规范中的 `✅ 正确` 示例
- 禁止出现规范中 `❌ 错误` 示例列举的模式
- 规范中的"禁止"、"必须"为硬性约束，等同于铁律

### 第四步：自检

每次产出前，对照规范条目进行自检：

```
BEFORE delivering any output:
1. IDENTIFY: 当前任务涉及哪些规范条目？
2. READ: 是否已读取这些条目的完整内容？
3. VERIFY: 产出是否符合所有条目中的 ✅ 示例？
4. CHECK: 产出是否避开了所有条目中的 ❌ 示例？
5. CODE REVIEW: 已编写代码必须执行 `ocr scan` 进行审查，确保无质量问题
6. GRAPH UPDATE: 审查通过后，执行 `index_repository` 重新索引知识图谱，并分析 git 变更
7. ONLY THEN: 交付产出
```

### 第五步：代码审查

完成代码编写后，按以下流程执行代码审查：

```
WHEN code is written (new feature / bug fix / refactor):
1. RUN `ocr scan`（扫描整个仓库的可审查文件）
   或 `ocr scan --path <具体路径>`（仅扫描目录）
2. READ 审查结果中的每一条 issue
3. FIX 所有问题后，重新 `ocr scan` 确认无残留
4. ONLY THEN 提交代码
```

> **提示**: `ocr` 还支持增量审查模式，如 `ocr review --commit <commitHash>` 审查指定提交，或 `ocr review --from main --dev feature` 审查分支间差异。

### 第六步：知识图谱更新

功能开发完成、代码审查通过后，**必须**更新 codebase-memory 知识图谱，确保后续开发能基于最新的代码结构进行分析：

```
AFTER code review passed and before final submission:
1. RE-INDEX repository（更新知识图谱）
   → 调用 index_repository(repo_path="<项目路径>", mode="full")
2. ANALYZE git changes（分析本次代码变更的影响范围）
   → 调用 detect_changes(project="<项目名>", scope="impact", depth=2)
   → scope 可选: "files"（仅文件列表）, "symbols"（文件+符号）, "impact"（影响分析）
   → base_branch 指定对比分支（默认 "main"），since 指定 git ref（如 "HEAD~5"）
3. VERIFY architecture（验证架构一致性，可选）
   → 调用 get_architecture(aspects=['structure', 'dependencies'])
4. CONFIRM no broken references（确认无断裂引用）
   → 调用 query_graph 检查关键模块的依赖关系是否合理
```

> **说明**: 知识图谱是后续所有代码搜索、影响分析、架构洞察的基础。功能交付后未更新图谱，会导致后续上下文缺失，等同于违反铁律6（FOLLOW EXISTING CODE FIRST）。
>
> **`detect_changes` 说明**: 该工具会自动运行 `git diff` 对比变更文件，并结合知识图谱进行影响分析，返回 `changed_files`（变更文件列表）和 `impacted_symbols`（受影响的符号/函数列表），是分析本次提交影响范围的标准手段。

## 设计文档路径铁律

每个项目工程必须建立项目级**需求迭代说明书**，每次需求新增、变更、取消都必须在其中登记；任何需求开发必须产出 PRD、概要设计、详细设计，路径固定。概要设计必须遵循企业标准模板（CDS-001~CDS-015），详细设计遵循GEN-002章节结构。

| 资产 | 路径 | 遵循规范 |
| ---- | ---- | -------- |
| 需求迭代说明书（项目级，每项目一份，持续追加） | `docs/需求迭代说明书.md` | 需求迭代说明书编写规范（RIT-001~008） |
| PRD | `docs/prd/{功能名称}-prd.md` | PRD编写规范（PRD-001~009） |
| 概设 | `docs/design/{功能名称}-conceptual.md` | 概要设计编写规范（CDS-001~015） |
| 详设 | `docs/design/{功能名称}-detailed.md` | 设计总纲GEN-002（§6~§12） |

登记关系：每个功能开发前，先在需求迭代说明书中登记需求编号（RQ-xxx）；PRD 引用该编号；状态矩阵登记 PRD / 概设 / 详设路径，保证"需求 → 设计 → 实现"全链路可追溯。

## 常见违规与纠正

| 你可能在想的 | 规范怎么说 | 正确做法 | 适用范围 |
| ------------ | ---------- | -------- | -------- |
| "RESTful风格更标准" | FW-002 / API：本组织平台 5 仅 POST | 使用POST + DTO；纯SpringBoot可按项目约定 | 视框架 |
| "SELECT * 简单省事" | DB-008：禁止 select * | 明确列出所需字段 | 全部适用 |
| "BeanUtils 拷贝省事" | JAVA-002：必须用 MapStruct | MapStruct Converter | 全部适用 |
| "单元测试不重要" | TEST：业务代码必须有单测，分支覆盖率≥70% | 每个 Service/Controller 编写对应 Test | 全部适用 |
| "先写代码再补设计" | 铁律4：NO CODE WITHOUT DESIGN DOC | 先产出 PRD+概设+详设 | 全部适用 |
| "需求变更不登记，直接改" | RIT-002：每次需求新增/变更/取消必须登记 | 变更落地前在 `docs/需求迭代说明书.md` 追加记录 | 全部适用 |
| "概要设计按GEN-002章节" | CDS-001：概要设计必须使用企业标准模板 | 使用一~四章企业模板，而非GEN-002 §1~§5结构 | 全部适用 |
| "写完就行，不用审查" | 铁律7：NO CODE WITHOUT CODE REVIEW & GRAPH UPDATE | 每次编码后执行 `ocr scan` 并重新索引图谱 | 全部适用 |
| "前端随便用 AntD 默认主题" | UI-002：主色 `#0053DB` Token 体系 | 使用规范 Token / ConfigProvider 主题 | 前端 UI |
| "列表用悬浮小卡片更好看" | UI-005：Split M 基线扁平列表 | 白底行项 + Active 左侧主色条 | 前端 UI |
| "一个区域多个 Primary 按钮" | UI-006：Primary 唯一 | 每区域仅一个 `type="primary"` | 前端 UI |
| "L3 内外都加阴影" | UI-004：仅 Mega-Card 外层阴影 | 内部模块仅边框、无阴影 | 前端 UI |

## 门禁检查

项目提供门禁脚本，用于在CI/CD流水线中自动校验代码质量。脚本位于 `../gates/` 目录下。

| 门禁 | 脚本路径 | 检查内容 | 通过标准 |
| ---- | -------- | -------- | -------- |
| 单元测试覆盖率 | `../gates/code-review/check_jacoco_coverage.sh` | 解析JaCoCo XML报告，校验分支覆盖率 | 分支覆盖率 ≥ 70% |

门禁脚本应在 `mvn test` 生成JaCoCo报告后执行，报告默认路径为 `target/site/jacoco/jacoco.xml`。
