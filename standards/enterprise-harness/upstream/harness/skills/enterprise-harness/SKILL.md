---
name: enterprise-harness
description: >-
  Loads the organization's enterprise harness: iron rules, design-rules standards,
  gates, hooks, and execution protocol from the repo's harness/ directory. Use when doing
  design, PRD, architecture, API/data design, Java/Spring coding, unit tests, config, DB,
  error codes, logging, code review, frontend UI, page layout, Ant Design Vue, or when the
  user mentions harness、规范、铁律、概设、详设、aPaaS、UI规范、页面结构. Always read
  authoritative files with the Read tool before writing code or docs.
---

# 企业级 Harness

本 skill 将仓库内 harness/ 目录作为唯一权威规范源。**禁止凭通用最佳实践或记忆替代原文。**

## 权威路径

下列路径均相对**仓库根目录**（克隆后的仓库根）。

| 资产 | 仓库内路径 |
| ---- | -------- |
| 快速指引 / 铁律 / 执行协议 | `CLAUDE.md` |
| Harness 入口 | `harness/AGENTS.md` |
| 规范索引 | `harness/context/design-rules/README.md` |
| 规范正文 | `harness/context/design-rules/` |
| 门禁 | `harness/gates/` |
| Hooks | `harness/hooks/` |

## 启动协议（每次相关任务）

1. **Read** `CLAUDE.md`（若本对话尚未读过）
2. **Read** `harness/context/design-rules/README.md`
3. 按场景 **Read** 对应标准文件（见下表）— 未读完相关条目前，不得写代码或设计文档
4. 按规范执行 → 自检 →（有代码则）`ocr scan` → `index_repository`

## 六条铁律（摘要；全文以 CLAUDE.md 为准）

1. **NO CODE WITHOUT SPEC** — 先查规范条目再写代码
2. **NO INVENTED PATTERNS** — 禁止发明规范已禁止或已规定的替代方案
3. **NO SKIP ON UNCERTAINTY** — 规范未覆盖必须问用户
4. **NO CODE WITHOUT DESIGN DOC** — 必须有 PRD + 概设 + 详设；应用编码等特殊标识须向用户确认
5. **NO CODE WITHOUT UNIT TEST** — 业务代码必须有单测，分支覆盖率 ≥ 70%
6. **FOLLOW EXISTING CODE FIRST** — 优先跟随现有工程风格；冲突时跟现有代码，无法判断则问用户

另见 CLAUDE.md 铁律 7：编码后必须 `ocr scan` + codebase-memory `index_repository`。

## 场景 → 规范文件（按需加载，勿一次读全）

路径前缀：`harness/context/design-rules/`（相对仓库根）

| 场景 | 文件 |
| ---- | ---- |
| 设计总流程 | `general-principles-standard.md` |
| 写 PRD | `prd-standard.md` |
| 领域/用例 | `domain-design-standard.md` |
| 架构/分层 | `architecture-standard.md` |
| 技术栈/模块结构 | `tech-stack-standard.md` |
| API 设计与实现 | `api-design-standard.md` |
| 数据/SQL | `data-design-standard.md` |
| 安全/缓存/可观测/性能 | `system-quality-standard.md` |
| Java/Spring/事务 | `java-coding-standard.md` |
| 单元测试 | `unit-test-standard.md` |
| 前端 UI / 页面 / 组件 | `ui-design-standard.md`（必读）→ `ui-structure-reference.md` → `ui-spec-agent-reference.html` |

## 设计文档路径

| 资产 | 路径 |
| ---- | ---- |
| PRD | `docs/prd/{功能名称}-prd.md` |
| 概设 | `docs/design/{功能名称}-conceptual.md` |
| 详设 | `docs/design/{功能名称}-detailed.md` |

## 交付自检门闩

```
1. IDENTIFY — 涉及哪些规范条目？
2. READ    — 是否已用 Read 读过原文？
3. VERIFY  — 符合 ✅ 示例？
4. CHECK   — 避开 ❌ 示例？
5. REVIEW  — 有代码则 ocr scan
6. GRAPH   — 审查通过后 index_repository
7. ONLY THEN — 交付
```

## Harness 附属能力

- **门禁**：`harness/gates/code-review/`（如 JaCoCo 分支覆盖率 ≥ 70%）
- **Hooks**：`harness/hooks/`（如设计文档检查 `design-doc-check.sh`）

需要细节时再 Read 对应文件；本 skill 只做导航与强制加载协议。
