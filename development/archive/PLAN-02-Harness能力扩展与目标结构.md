# 方案 2：Harness 能力扩展与 `.harness` 目标结构

> ⚠️ 已被 [方案 2 修订版（加法版）](PLAN-02R-Harness完整壳子规划-加法版.md) 取代。本旧版包含移动现有 `tasks/<id>/runs` 等非加法建议，不作为实施依据。

> 承接：[方案 1](PLAN-01-项目感知Harness初始化.md)、[方案 1 的参考分析](PLAN-01-参考优秀实践分析.md)  
> 日期：2026-12-18  
> 范围：在 starlink-harness（0.3.1）基础上，围绕 **task 管理 / 记忆管理 / 日志管理 / Workflow / subAgent / 角色 prompt** 做能力扩展，并预留 repo-wiki 等后续扩展。
>
> 本文件是设计稿，不修改当前 install。

---

## 0. 设计结论（先看这一页）

对 starlink-harness 的核心判断：

- 现在它是 **“通用角色 + 任务文件 + 简单 Loop”** 的轻量脚手架；
- 缺的不是“更多的 prompt”，而是 **分层、状态、索引、生命周期**：
  1. 任务状态：`task.json` 是源，需要 machine-readable index / 依赖 / next；
  2. 记忆：要区分 **静态项目事实（analysis） / 经验（memory） / 当前任务上下文（context） / 代码 wiki**；
  3. 日志：要有一条 **跨任务 append-only 事件账本**，并且 run 证据和 task 状态分离；
  4. Workflow：要从“一份 md 指导”变成 **可声明 roles/steps/artifacts/gates** 的定义；
  5. subAgent：要复用现有 `roles/` + `subtasks/`，不用新造一套独立系统；
  6. 角色 prompt：要变成 **角色定义 + 项目上下文切片 + 任务上下文** 的组装，而不是一份固定的通用文字；
  7. 扩展：要给 `extensions/` 正式接口，**repo-wiki** 通过它接入，不和 `analysis`、`memory` 混在一起。

目标 `.harness` 可以概括为 **五层**：

```text
入口 / 契约层   project.md, CONTRACT.md, config.json
知识层          profile.json, analysis/, memory/, wiki/
执行层          roles/, prompts/, workflows/, tasks/
证据层          logs/events.jsonl, logs/runs/
扩展层          extensions/, adapters/, runtime/
```

---

## 1. 参考仓库对本方案的直接输入

| 能力 | 主要参考 | 吸收的具体机制 | 对 starlink-harness 的落地 |
|---|---|---|---|
| **task 管理** | Task Master | `tasks.json` 的 id/status/dependencies/priority/subtasks/testStrategy/metadata；`next` | `tasks/index.json`、`task.json` 增加 `depends_on`、稳定验收 ID、next/关系图 |
| | BMAD v7 | Ticket Tree、`tickets.toml` 的 after/covers/verify/hitl/risk、plan frontmatter status | `task.json` 状态机与依赖字段；STORY/子任务不要照搬多层级 |
| | Spec Kitty | `wps.yaml` 稳定 WP manifest、IC→WP 追踪、review/accept/merge | 机器可读 `index.json`、`task.json.workflow` + `workflow_version` |
| | GSD Core | `.planning` 的 STATE/PLAN/SUMMARY/VERIFICATION；任务状态不靠聊天 | task 状态、check 证据、归档；`context.md` 的 "继续点" |
| | OpenSpec | change 的 tasks.md 是进度唯一来源；归档 | 保持 `task.json` 单一事实源；derive 索引不能手改 |
| **记忆管理** | Compound Engineering | `docs/solutions/` 经验回写；U1 稳定单元 ID + 测试场景；review receipt | `memory/lessons`、`memory/decisions`；任务验收引用 ID |
| | ECC | Memory Vault 与 transcript 分离；fresh-context reviewer；skills 按需加载 | memory 与 logs 分离；按需加载 memory 片段 |
| | GSD Core | `.planning/threads` 持久知识；STATE.md "last known good" | memory 索引与 freshness；`context.md` 是当前任务记忆 |
| | Spec Kitty | charter / retrospective | `.harness/memory/decisions` 记录长期决策和 retro |
| | Spec Kit | `constitution.md` 作为项目硬原则 | `project.md` 的 "项目硬规则 / 优先级" |
| **日志管理** | LongHorizon-Harness | `events.jsonl`、按 round 的完整输入输出、report | 项目级 append-only `events.jsonl` + run 证据目录 |
| | LoopForge | 节点 artifacts、审批、失败可重跑；script gate 用 exit code | 每个 run 的 `run.json` + `gate-N.log` + 可查询事件 |
| | GSD Core | SUMMARY / VERIFICATION / UAT 与状态分开 | 日志不替代 task 状态；只记录发生了什么 |
| **Workflow** | Spec Kit | workflow 定义 + run state + review gate + shell step；可组合 | `workflows/index.json` 的 metadata + 原 `workflow.md` prompt |
| | OpenSpec | change 的 proposal/design/tasks/verify；可迭代 | 每个任务引用 workflow id / version；有阶段输出文件 |
| | BMAD v7 | 角色按 workflow 绑定；阶段产出、gate、review | `workflow.roles`、`required_artifacts`、`required_gates` |
| | LoopForge | Agent / Script / Human gate / sub-LOOP 节点 | 第一版用声明式 metadata；未来可接可执行 workflow engine |
| | Superpowers | 设计→计划→TDD→review→verify；计划每步可验证 | `prompts/templates`、角色 prompt 里的证据要求 |
| **subAgent** | Superpowers | fresh context per task + fresh reviewer；独立 review | subtask 用 handoff.md 启动，result.md + optional review.md 关闭 |
| | BMAD / ECC | 角色定义与工具权限；agents 目录 | `roles/index.json` + 保持 `.opencode/agents/harness-*.md` |
| | LoopForge | 角色带 prompt/executor/model/rules/skills/gates | 角色注册表可扩展字段（executor/model 留给 host adapter） |
| | Spec Kitty | work package 的 scope/lane/status | `subtask.json.scope[]` / review / status |
| **角色 prompt** | Agent OS | Discover Standards、标准索引、按需 inject | `analysis` topics + `profile.json.documents[].load_for` |
| | ECC | skills 稀疏加载、fresh-context | role prompt 拆成：角色定义 + 共享规则 + 项目切片 + 任务切片 |
| | BMAD | 分层配置（base → team → personal） | `analysis/*.md`（生成）→ `notes.md`（项目人工）→ local 覆盖 |

---

## 2. `.harness` 目标目录结构（改造后）

图例：`[已有]` 现有、`[改]` 现有但字段/内容扩展、`[新]` 新增；`[可选]` 可延后启用。

```text
.harness/
├── README.md                              [新] 目录地图 / 读写规则 / 阅读顺序
├── CONTRACT.md                            [改] 通用契约；补上“先读 project.md + analysis”
├── project.md                             [改] 一页入口：摘要、硬规则、导航、人工补充区
├── profile.json                           [新] 机器可读的项目事实（方案 1）
├── config.json                            [改] gates / loop / logging / extensions / workflows
├── manifest.json                          [已有] 受管 kit 文件版本与哈希
├── run.py                                 [已有]
├── runtime/
│   └── harnesskit/                        [改] 增加 analyze / memory / logs / 扩展示例
├── analysis/                              [新] 静态项目分析（可重生成）
│   ├── index.json                         [新] topics → file / load_for / freshness
│   ├── overview.md
│   ├── architecture.md
│   ├── conventions.md
│   ├── quality.md
│   ├── ownership.md
│   ├── risks.md
│   ├── glossary.md
│   └── notes.md                           [人工，不覆盖]
├── prompts/                               [新] 共享 prompt 片段与任务模板
│   ├── README.md
│   ├── shared-rules.md                    [通用硬约束：证据、先读、未知、范围]
│   └── templates/
│       ├── task-brief.md
│       ├── task-plan.md
│       ├── task-context.md
│       ├── subtask-handoff.md
│       ├── subtask-result.md
│       ├── review.md
│       └── delivery.md
├── roles/                                 [改] 角色 / subAgent 定义
│   ├── index.json                         [新] role registry：prompt、workflows、
│   │                                          mode、load_for、review_required…
│   ├── lead.md  product.md  architect.md  ...
│   └── custom/                            [可选] 团队自定义角色
├── workflows/                             [改] workflow 注册 + 人工可读定义
│   ├── index.json                         [新] workflow registry：roles/steps/artifacts/gates
│   ├── README.md                          [新] 如何加 workflow
│   ├── quick.md  complex.md  bugfix.md  research.md  [已有]
│   └── custom/                            [可选] 自定义流程
├── tasks/                                 [改] task 账本
│   ├── index.json                         [新/派生] 任务总览、状态、依赖、next（不可手改）
│   └── <task-id>/
│       ├── task.json                      [改] 状态/依赖/验收 ID/关系/工作流
│       ├── brief.md  plan.md  context.md
│       ├── delivery.md
│       └── subtasks/<subtask-id>/
│           ├── subtask.json               [新] 角色、范围、依赖、状态、review 要求
│           ├── handoff.md                 [已有]
│           ├── result.md                  [已有]
│           └── review.md                  [新，可选] 独立审查结果
├── memory/                                [新] 可复用经验与决策（人工/Agent 维护）
│   ├── README.md
│   ├── index.json                         [新] 条目索引：id/type/tags/scope/status/freshness
│   ├── decisions/                         [新] ADR-0001-*.md
│   ├── lessons/                           [新] L-0001-*.md
│   └── inbox/                             [新] 候选记忆，待复核后才纳入 active
├── logs/                                  [新] 跨任务日志 / 运行证据
│   ├── README.md
│   ├── events.jsonl                       [新] append-only 事件账本
│   ├── runs/<run-id>/                     [改/迁移] run.json、prompt.md、
│   │                                          worker.json、worker.log、gate-*.log、check.json
│   └── archive/                           [新] 按月/按策略归档
├── wiki/                                  [可选/新] repo-wiki 等生成的代码知识
│   ├── README.md
│   ├── index.json                         [新] 页面索引 + source_paths + freshness
│   ├── meta.json                          [新] 生成器、提交、input_digest
│   └── pages/
│       ├── architecture/
│       ├── modules/
│       ├── flows/
│       └── concepts/
├── extensions/                            [新] 扩展点
│   ├── index.json                         [新] enabled / version / capability
│   └── repo-wiki/
│       ├── manifest.json                  [新] extension 元数据
│       ├── config.json                    [新] 来源、输出、刷新策略
│       └── state.json                     [新] 最近一次运行
├── adapters/
│   └── trae.md                            [已有]
├── backups/                               [已有] 安装/升级回滚快照
└── .lock/                                 [已有] 运行期锁
```

### 2.1 和当前 v0.3.1 的关系

- 不删除、不改名：`CONTRACT.md`、`roles/*.md`、`workflows/*.md`、`tasks/<id>/{brief,plan,context,task,delivery}`、`subtasks/<id>/{handoff,result}`、`runs/` 等等；
- 新增的东西都是**向内的扩展**，通过 `index.json` 和 `task.json` 的 additive 字段接入；
- `analysis/`、`memory/`、`logs/`、`wiki/`、`extensions/` 是 **项目数据**，不进 `manifest.json` 受管哈希；
- `tasks/<id>/runs/` 在 v0.4 可以迁移到 `logs/runs/<run-id>/`；旧路径保留读兼容（`task.json.runs` 记录 run id）；迁移由 `upgrade` 提示或 `migrate` 命令执行，不直接强搬；
- 每个新增状态/字段都带 `schema_version`；旧 task.json 不写新字段也能读，缺省值为空/默认；
- `config.json` 增加字段为可选；旧 `loop`/`gates` 不变。

---

## 3. Task 管理

### 3.1 改造目标

- 任务状态**单一事实源**：`tasks/<id>/task.json`；`tasks/index.json` 是从它推导出的索引，不允许手工维护，避免双写。
- 支持依赖、优先级、稳定验收 ID、workflow 关联、**可推荐下一个任务**。
- 子任务有独立文件，能表达 scope、角色、依赖、review 状态。

### 3.2 `task.json` 建议字段（在 0.3.1 上追加）

```json
{
  "schema_version": 2,
  "id": "order-cancel",
  "kind": "complex",
  "workflow": {"id": "complex", "version": 1},
  "title": "订单取消接口幂等",
  "status": "in_progress",
  "priority": "high",
  "tags": ["backend", "api"],
  "depends_on": ["task-orders-foundation", "F-001"],
  "acceptance": [
    {"id": "A-001", "text": "重复取消只生效一次", "verify": "typecheck"},
    {"id": "A-002", "text": "新增回归测试", "verify": "run: order-cancel test"}
  ],
  "subtasks": {
    "backend-a1b2c3d4": {
      "role": "backend", "scope": ["src/services/order"], "status": "ready",
      "dependencies": [], "review_required": true
    }
  },
  "runs": ["r-20261218-001"],
  "last_check": "logs/runs/r-20261218-001/check.json",
  "source": "issue#123",
  "supersedes": null,
  "created_at": "…", "updated_at": "…"
}
```

- **状态机**：沿用现有 `ready → in_progress → checks_passed → done`，加 `blocked` / `cancelled`；所有变更写 event。
- **acceptance** 的旧字符串数组兼容读取；新格式（对象）提供稳定 ID。
- `depends_on` 允许引用 task id 或 `G-xxx` gap ID（见 analysis），但真正阻塞只由 task 依赖决定。
- `workflow` 旧数据缺省时回填为 `{"id": kind, "version": 1}`。
- **next 规则**：只推荐 `ready` 且 `depends_on` 已完成的；优先级 = priority → dependency 顺序 → 更新时间。
- **任务选择/看板**：`task list` 多返回状态/依赖；可增加 `task next`（后续也可供 opencode 主 session 用）。

### 3.3 `tasks/index.json`

由 `task.json` 派生，字段很少：

```json
{
  "schema_version": 1,
  "generated_at": "…",
  "tasks": [
    {"id":"order-cancel","title":"…","kind":"complex","status":"in_progress",
     "depends_on":["…"],"updated_at":"…","needs_review":true}
  ]
}
```

**不要**把 index 当第二事实源：任何时候重建都应与 task.json 一致；`doctor` 可以校验不一致。

### 3.4 已验证 / 引用

- Task Master：状态、依赖、priority、next、metadata 字段；
- BMAD：`after` / `covers` / `verify` / `hitl` / `risk`；
- Spec Kitty：稳定 WP manifest、IC→WP 追踪；
- GSD：任务执行后的 SUMMARY / VERIFICATION 和状态持久化；
- OpenSpec：进度以声明式 checkbox 为唯一来源（我们用 task.json 做唯一来源，但保留 human redable 的 brief/plan）。

---

## 4. 记忆管理（Memory）

### 4.1 四类记忆，不能混

| 层 | 内容 | 是否自动生成 | 生命周期 |
|---|---|---|---|
| `analysis/` + `profile.json` | 从仓库配置/代码/文档**分析**出的项目事实、约定、命令 | 是，可刷新 | 随输入 digest 刷新 |
| `memory/` | 工作后沉淀的**决策、经验、踩坑** | 人工确认/由任务写候选 | 长期，可 superseded/stale |
| `tasks/<id>/context.md` | 本次任务的发现、进度、决策 | 执行过程中维护 | 任务生命周期 |
| `wiki/` | 代码叙事知识（repo-wiki） | 外部/扩展生成 | 可重建、可 stale |

> 不要把“项目事实”“任务笔记”“历史经验”“代码 wiki”混进同一个 Markdown；否则不可检索、不可判断新鲜度、上下文会膨胀。

### 4.2 `memory/` 结构

```text
memory/
├── README.md               # 什么值得记、怎么写、何时作废
├── index.json              # 机器索引（见下）
├── decisions/              # ADR-0001-use-pinia-for-session.md
├── lessons/                # L-0001-pnpm-lint-fixes-source.md
└── inbox/                  # 候选：candidate-*.md（待复核）
```

`index.json` 每项示例：

```json
{
 "id": "L-0001",
 "type": "lesson",
 "title": "pnpm lint 会 --fix，不能作为 gate",
 "path": "memory/lessons/L-0001-pnpm-lint.md",
 "status": "active",
 "tags": ["pnpm", "quality-gate"],
 "paths": ["package.json"],
 "source_task": "task-…",
 "created_at": "…",
 "last_verified": "…",
 "superseded_by": null,
 "confidence": "verified"
}
```

条目正文最小字段：Context / What（结论）/ Why / How to apply / Evidence（文件/命令/任务id/日期）。

- 新记忆先放 `memory/inbox/`，状态 `candidate`；经复核/`task finish` 后升为 `active`。
- `superseded` 只追加新记录并链接旧 id，不删除历史；`stale` 在关联的 `input_digest` 或路径变化时标记。
- 读取时按当前任务的 `tags/paths` 过滤，只注入 top N 短摘要 + 索引 id，不整篇灌入。
- 绝不自动记录原始 transcript、密钥、临时日志为 memory。
- 借鉴：Compound 的 `docs/solutions` 回写；ECC Memory Vault 的「不可信上下文」意识；GSD `threads`；Spec Kitty retro；Superpowers 的稳定 ID / evidence。

### 4.3 记忆采集点

- `task finish`：用户可选写 `lessons`（需证据，由人/lead 确认）；
- bugfix 完成：根因 + 防复发约定 → 候选 lesson；
- 架构/依赖/流程变更：decision record；
- `analyze --refresh`：更新的是 `analysis/`，不会把推测写进 memory。

---

## 5. 日志管理（Logs）

### 5.1 目标

- **事件**：append-only，跨任务可查；
- **运行证据**：完整、可复盘，但不复制进 prompt；
- **分离**：日志 ≠ 任务状态；task.json 是状态源，logs 是 evidence。

### 5.2 `logs/` 结构

```text
logs/
├── README.md
├── events.jsonl                 # append-only, 每行一个 JSON
├── runs/
│   └── <run-id>/
│       ├── run.json             # 摘要：task/workflow/prompt argv/耗时/退出码/
│       │                        # 输入 digest/状态/门禁结果/artifacts
│       ├── prompt.md            # 实际发送给 worker 的 prompt
│       ├── worker.log           # 原始 stdout/stderr（可有上限）
│       ├── worker.json          # 结果/退出码/时长等
│       ├── gate-0.log …         # 每个 gate 的日志
│       └── check.json           # 机械检查结果（fingerprint、gates）
└── archive/                     # 按时间/大小归档（可压缩）
```

- v0.4 计划将当前 `tasks/<id>/runs/<run-id>/` 统一到 `logs/runs/`；`task.json.runs` 保存 run id。迁移前旧路径仍可读，`migrate` 后再移动。
- 每条 `events.jsonl`：

```json
{"ts":"2026-12-18T12:00:00Z","event":"check.finished","task":"…","run":"r-001","ok":false,"gates":["typecheck"]}
```

事件类型建议（只存元数据，不存密钥/prompt 正文）：

`init`, `analyze.refresh`, `task.created`, `task.status`, `task.finished`,
`subtask.created`, `subtask.collected`, `subtask.reviewed`,
`check.started`, `check.finished`, `loop.round`, `loop.finished`,
`memory.proposed`, `memory.activated`, `memory.stale`,
`wiki.refreshed`, `extension.state`.

- **保留/轮转**：`config.json` 增加 `logging`：`max_run_log_bytes`、`retention_days`、`max_runs_per_task`；超过大小/时间移入 `logs/archive/`。归档不参与 prompt。
- **敏感信息**：event 不写 env 值/API Key；worker 日志保持现有本地，但生成报告/摘要前应脱敏（后续实现）。
- **可恢复**：run 可以从 `logs/runs/<run-id>` 找到 prompt、输入 digest、门禁、结果；`task.json` 状态异常时以这些证据重建/判断。
- **关联性**：run.json 可存 host session id（如 opencode session id）作 `session_ref`，不默认复制整份 host transcript。
- 借鉴：LongHorizon 的 events + report；LoopForge node artifact；GSD 的 summary/verification；GSD/ECC 的「状态和证据分开」。

---

## 6. Workflow

### 6.1 当前问题

当前 `.harness/workflows/quick.md` 等只有步骤/建议角色/交付物的自然语言，没有：
- 机器可读的 required artifacts/gates；
- workflow→roles 的绑定；
- subagent 使用条件；
- 版本；
- 状态/进度关联。

### 6.2 目标结构

保留既有 `workflows/<id>.md`（Agent 读的说明），增加：

```text
workflows/
├── README.md
├── index.json
├── quick.md  complex.md  bugfix.md  research.md
└── custom/                      # 可选
```

`index.json` 示例：

```json
{
  "schema_version": 1,
  "workflows": {
    "quick": {
      "title": "快速研发",
      "when": "范围小、可一次性验证的小改动",
      "prompt": "quick.md",
      "roles": ["lead", "frontend", "qa", "reviewer"],
      "required_artifacts": ["plan.md", "context.md", "delivery.md"],
      "required_gates": ["typecheck", "lint"],
      "subagent_policy": {"allowed": true, "required": false,
                           "fresh_context": true, "review_required": true},
      "loop": {"max_rounds": 3, "timeout_seconds": 300},
      "version": 1
    }
  }
}
```

- `workflow.required_gates` 引用 `config.json.gates` 的 name；
- `workflow.roles` 要存在 `roles/index.json`，`doctor` 校验；
- 任务 `kind` 就是 workflow id；`task.json.workflow.version` 记录创建时版本；
- 可以不加新命令；第一版这些 metadata 只用于 prompt / doctor / 任务创建；未来工作流引擎可直接读取；
- 自定义 workflow = `.harness/workflows/custom/<id>.md` + `index.json` 注册；未注册文件 `doctor` 提示；
- 需要按任务类型默认：`quick` 可小改、`complex` 完整设计、`bugfix` 复现优先、`research` 来源/日期；
- 借鉴：Spec Kit 的 workflow/extension/preset；OpenSpec 的 change 文档；LoopForge 节点/审批；Spec Kitty 的 WP/accept；Superpowers 的 TDD/verification；BMAD 的阶段产物。

---

## 7. SubAgent

### 7.1 不新造一套 agent 系统

当前已有：
- `.harness/roles/*.md`（角色定义）
- `.opencode/agents/harness-*.md`（host 注册的 subagent）
- `.harness/tasks/<id>/subtasks/<child>/handoff.md/result.md`（handoff）

所以把 subAgent 能力落在 **roles registry + subtask 文件** 即可，不需要 `.harness/subagents/` 这套重复目录。

### 7.2 `roles/index.json`（也是角色 prompt 注册表）

```json
{
  "schema_version": 1,
  "roles": {
    "frontend": {
      "title": "前端工程师",
      "prompt": "frontend.md",
      "mode": "subagent",
      "workflows": ["quick", "complex", "bugfix"],
      "context_topics": ["architecture", "conventions", "ownership"],
      "write_scope_from": "analysis/ownership.md#frontend",
      "fresh_context": true,
      "review_required": true,
      "default_model": null
    },
    "reviewer": {"mode": "subagent", "fresh_context": true, "write_scope": []}
  }
}
```

- 角色提示 = `roles/<id>.md`；
- `context_topics` 与 `analysis/index.json` / `profile.json.documents[].load_for` 对齐；
- `write_scope_from` 指向 `analysis/ownership.md` 的对应段落，**约定**而非安全边界；
- `default_model` 先留空，由 host adapter 或用户配置；
- `host adapter` 负责把 role 注册成 `.opencode/agents/harness-<id>.md`（当前已存在）；
- `doctor` 校验：所有 workflow 的角色存在，role 的 prompt 文件存在，topic 可解析。

### 7.3 `subtask.json`

```json
{
  "schema_version": 1,
  "id": "frontend-a1b2c3d4",
  "parent": "task-…",
  "role": "frontend",
  "title": "实现筛选交互",
  "scope": ["src/components/Filter.tsx", "src/views/…"],
  "dependencies": ["backend-e5f6g7h8"],
  "status": "ready",
  "review_required": true,
  "agent": {"host": "opencode", "model": null, "session_ref": null},
  "created_at": "…",
  "collected_at": null,
  "result_hash": null
}
```

- 生命周期：`created → ready → in_progress → result_ready → reviewed → collected`（或 `blocked/failed`）；与当前 `collect` 的 `ready→collected` 兼容，旧数据无 review 字段仍可读。
- **handoff.md** 必须包含：目标、范围、禁止修改的路径、输入/依赖、验收、输出格式、可用 gate；
- **result.md** 必须包含：成果、证据/命令/日期、风险、未决问题；
- **review.md**（可选）由 fresh-context reviewer 写：对 result 的审查结论；`review_required` 时 `collect` 才能成功；
- **fresh context**：subagent 只拿 handoff + 对应的 analysis 切片 + memory top-N，不带父会话长历史；
- 并行：按 scope 判断重叠；不自动 worktree（后续可接 Spec Kitty 风格 worktree lane）；
- 沿用原命令：`task delegate` 创建 subtask；`task collect` 收集，不要求新命令。

---

## 8. 角色 Prompt 设计

### 8.1 从“固定角色文案”变成“组装”

角色 prompt 建议由以下段拼装（运行时）：

```text
1. 系统/工具权限（host 提供）
2. CONTRACT.md 的项目不可违背规则
3. roles/<role>.md：角色职责、范围、输出格式
4. project.md 的硬规则/摘要
5. analysis 中该角色需要的 topics（按 roles/index.json.context_topics）
6. workflow 的步骤与验收（按 task.kind）
7. task brief / acceptance / context 的相关切片
8. memory 检索命中的 top-N（带 id）
```

**不要**每次把 `analysis` 全部内容丢进去；使用 `profile.json.documents` + `roles.index.context_topics` 做稀疏注入。

### 8.2 角色 prompt 的必备约束

所有角色共享、可由 `prompts/shared-rules.md` 统一维护：

- 先读 `project.md` 和本角色需要的 `analysis` 部分；不要假设未确认事实；
- `profile.json` 中 `inferred/unknown` 不能当 `verified`；
- 执行任务时只改自己的 scope；超范围先交回；
- 声称完成前必须有可复现的命令/证据；不能用“应该可以”/“测试通过”无日志；
- 没有证据就输出 `unverified` / `needs_confirmation`；
- 不要把历史 memory 当作政策；它就是上下文，引用要带该 memory 的 id；
- 必须使用 `prompts/templates` 规定的 handoff/result 格式（若存在）。

### 8.3 角色专属片段

- `frontend`：Vue `<script setup lang="ts">`、组件复用、a11y、空态/错误态、组件目录边界；
- `qa`：优先风险/验收；无测试时先提测试方案，不伪造测试；
- `reviewer`：read-only，独立审查，不复述实现者结论；
- `architect`：只在跨模块/路由/权限/状态/构建配置时被拉入；
- `lead`：只做拆解、整合、验收，不越权写代码（或按用户配置）；
- `devops`：部署/CI/迁移，明确高风险动作待人工确认。

### 8.4 Prompt 模板与版本

- `prompts/templates/` 模板用于 `task new` / `delegate` 生成 brief/handoff/plan/context/result/review/delivery 文件；
- 每个 task/subtask 记录 `template_version`，`config.json` 可控制；
- prompt 每次实际执行后由 `logs/runs/<run-id>/prompt.md` 保存快照（现有）；便于回放与 diff；
- 可读 + 机器校验：index.json 记录 prompt 文件哈希/版本（可选）。

---

## 9. repo-wiki / 扩展设计

### 9.1 扩展层

```text
extensions/
├── index.json                    # enabled: [{id, version, capabilities}]
└── repo-wiki/
    ├── manifest.json             # id/name/version/api_version/capabilities
    ├── config.json               # source_path, output, refresh, enabled
    └── state.json                # last_run, status, errors
```

扩展示例：

```json
{
  "id": "repo-wiki",
  "name": "Repo Wiki",
  "version": "0.1.0",
  "api_version": 1,
  "capabilities": ["wiki"],
  "entrypoints": {"refresh": "scripts/refresh.py"}
}
```

**扩展接口（建议预留，不先实现全部）**：

| 扩展点 | 作用 |
|---|---|
| `analyze.collect` | 给 profile/analysis 添加事实（带 evidence） |
| `workflow.provide` | 添加 workflow metadata |
| `role.provide` | 添加角色/prompt 片段 |
| `memory.provide` | 提供检索/长期记忆来源 |
| `wiki.provide` | 提供页面/索引 |
| `gate.provide` | 提供候选 gate |

安全：扩展代码不自动执行；必须 `extensions/index.json` 显式启用；只信任本项目已审阅的扩展；`doctor` 显示 extension 状态；产物命名空间隔离。

### 9.2 `wiki/` 结构

```text
wiki/
├── README.md
├── index.json               # pages[]: id,title,path,tags,source_paths,updated_at,stale
├── meta.json                # generator/version, source_commit, input_digest, generated_at
└── pages/
    ├── architecture/system-overview.md
    ├── modules/api.md
    ├── flows/auth-login.md
    └── concepts/permission.md
```

`wiki/index.json` 示例：

```json
{
  "schema_version": 1,
  "pages": [
    {"id":"W-001","title":"API 层","path":"pages/modules/api.md",
     "source_paths":["src/api"],"tags":["api"],"stale":false}
  ]
}
```

- **`wiki/` 是可选派生层**：可以从头重建，不能当 source of truth；所有结论应引用 `source_paths` 或 commit。
- `analysis/` 来自配置/manifest，偏“确定事实”；`wiki/` 来自 repo-wiki/LLM，偏“叙述知识”，可能 inaccurate → 每条带 `confidence` / 引用。
- `wiki/meta.json` 记录 `input_digest`、`source_commit` → `doctor` 可提示 stale；
- `repo-wiki` 可以支持两种接入：
  1. 外部 repo-wiki 输出到自己的目录（如 `.repo-wiki/`）：在 `extensions/repo-wiki/config.json` 声明 `source_root`，适配器构建 `wiki/index.json` 的投影；
  2. 直接输出到 `.harness/wiki/`。
- 只在任务涉及 `source_paths` 时加载对应 wiki 页面（类似 `documents.load_for`）。
- 未来可接：repo-wiki、DeepWiki 类生成器、issue tracker、CI bridge、code search、设计文档同步等，均走扩展接口。

### 9.3 三层知识的关系

```text
analysis/    “从配置事实和分析扫描得到的项目快照”   —— 可靠、可重算
memory/      “团队工作沉淀的决策/经验”               —— 人工/任务认可，长期
wiki/        “代码叙事知识（可选派生）”              —— 可重建、需引用代码
```

三者都进 `profile.json.documents` 的 topic 索引，按 `load_for` + 关键词/路径检索注入；不能整库喂给 Agent。

---

## 10. 分阶段实施（建议）

### P0：v0.4 扩展基础（先做）

- `.harness/README.md`；
- Plan 1 的 `analysis/` + `profile.json` + `project.md` 项目分析；
- `roles/index.json`（至少含 prompt、workflows、context_topics）；
- `workflows/index.json`（roles/steps/artifacts/gates/version）；
- `tasks/index.json` 生成器 + `task.json` 的 depends_on / acceptance ID / workflow 字段（additive）；
- `logs/events.jsonl`（append-only，写 check/loop/task 状态变更）；
- `memory/` 空骨架 + `README`；
- `prompts/templates/` 及 `task new/delegate` 使用；
- `doctor` 校验：缺的 index、非法流程引用、gate 未验证、stale。

### P1：v0.5

- `subtask.json` + `review.md` + collect 的 review gate；
- memory CLI：`memory add/recall/approve/stale`；
- 日志迁移 `tasks/.../runs` → `logs/runs` + 轮转/归档；
- `task next`、依赖图；
- 结构化 `workflow` 校验与 `required_gates`；
- prompt 组装/上下文裁剪（按 topic 注入）。

### P2：v0.6

- `extensions/index.json` 接口；
- `wiki/` + `extensions/repo-wiki` 适配；
- repo-wiki / issue tracker 集成；
- 语义 memory recall、workflow 可执行引擎、worktree subagent lanes（从 Spec Kitty/LoopForge 借）。

> 不建议一次把所有目录都写满。P0 先建立“事实/状态/证据”的骨架和兼容层；其余都是在这个骨架上的插件，不要反过来让框架变成重流程。

---

## 11. 关键接口 / 状态约定

1. **真实状态只有一份**：task status → `tasks/<id>/task.json`；index 是派生缓存。
2. **事实有来源**：profile/analysis 每条有 source/confidence/input_digest；memory 有 evidence/id。
3. **事件不重写**：`logs/events.jsonl` 只 append；task.json state 由事件驱动但以 task.json 为准，可对账。
4. **生成 vs 人工**：`analysis/` 可重生成；`memory/`、`notes.md` 人工维护；`wiki/` 可重建；它们都不进受管 `manifest.json`。
5. **按需加载**：`profile.json.documents[].load_for` + `roles/index.json.context_topics` + `workflow` 控制 prompt 大小；不要全量读。
6. **schema 可演化**：每个 JSON 带 `schema_version`；先加 optional 字段，旧数据默认可读；`migrate`/`upgrade` 负责升级；损坏的 index 可重建。
7. **安全**：不读 .env 值；日志脱敏；extensions 不自动运行；scope 不能冒充 sandbox。

---

## 12. 验收标准（本设计落地时）

- 现有 v0.3.1 项目 upgrade 后原有功能正常；旧 task.json、旧 workflows、旧 roles 仍能读；
- `vue3-element-admin-master` 上出现 `analysis/`、`profile.json`、`roles/index.json`、`workflows/index.json`、`tasks/index.json`、`memory/`、`logs/events.jsonl`；
- `task new` 创建的 task.json 有 workflow/acceptance IDs；`task next` 能按 depends_on 给建议；
- `logs/events.jsonl` 在 task/check/loop/finish 后出现事件；run 证据可通过 run id 找；
- `memory add`（或 task finish 候选）写入 `inbox`，可以 approve 后 active；不会自动污染 prompt；
- `extensions/repo-wiki` 启用或禁用不影响其他功能；生成 wiki 不影响 `analysis` 事实；
- `doctor` 能报告：gate 未验证、缺测试、missing index、stale analysis、wiki 过期等；
- 仍保持 stdlib only；所有新增文件都是可 diff / 可编辑的文本。
