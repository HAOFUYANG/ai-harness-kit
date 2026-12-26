# 方案 2 修订版：starlink-harness 的完整 Harness 壳子规划（加法版）

> 承接：[方案 1](PLAN-01-项目感知Harness初始化.md)、[参考分析](PLAN-01-参考优秀实践分析.md)  
> 日期：2026-12-18  
> 校正：上一版把 `tasks/<id>/runs` 搬到 `logs/runs`、新增 `subtask.json` 等做法，会破坏现存结构。本版**全部撤回**，改为：**现有结构只做加法，路径、数据源、命令语义都保留。**

---

## 0. 第一原则：现有 `.harness` 是地基，不改骨架

现有安装（v0.3.1，opencode-only）的这些路径、文件名、语义保持不变：

```text
.harness/
├── CONTRACT.md
├── project.md
├── config.json
├── manifest.json
├── run.py
├── runtime/harnesskit/*.py
├── roles/{lead,product,researcher,architect,frontend,backend,qa,reviewer,devops}.md
├── workflows/{quick,complex,bugfix,research}.md
├── backups/*
├── .lock/
└── tasks/<id>/
    ├── task.json
    ├── brief.md
    ├── plan.md
    ├── context.md
    ├── delivery.md
    ├── subtasks/<subtask-id>/{handoff.md,result.md}
    └── runs/<run-id>/{prompt.md,worker.log,worker.json,gate-N.log,check.json}
```

另外保持：

```text
.opencode/agents/harness-*.md
.opencode/commands/harness-*.md
AGENTS.md
```

### 加法规则

1. **不移动、不重命名、不合并**现有文件/目录。
2. **不改已有字段的含义**；`task.json`、`config.json` 只加可选字段；旧文件缺新字段时按默认值读。
3. **不换权威数据源**：
   - task 状态仍以 `tasks/<id>/task.json` 为准；
   - 运行证据仍在 `tasks/<id>/runs/<run-id>/`；
   - 运行历史不搬到 `logs/` 下；
   - 受管文件仍用 `manifest.json`；新增的项目数据（analysis/memory/logs）**不加入**受管哈希。
4. **新增能力默认通过新文件 + 新可选字段出现**；不要求用户立刻全部使用。
5. **角色/工作流/任务数据可以新增，但不替换**；旧路径、旧命令 `task new/list/show/delegate/collect/accept/finish`、`check`、`loop`、`status`、`doctor` 保持可用。
6. 如果旧 task.json 没有新字段：不破坏、能继续执行；需要时自动推导默认值（例如 `workflow = kind`）。

> 上一版中“`logs/runs` 替代 `tasks/<id>/runs`”“`subtask.json` 做第二事实源”“改 workflow 目录为目录结构”都取消。

---

## 1. 这个 Harness 的完整壳子是什么

starlink-harness 不是一个 agent runtime，而是装在仓库里的 **工程协作壳**：

```text
┌──────────────────────────── 业务仓库 ────────────────────────────┐
│ 源代码 / 依赖 / 配置 / CI / docs                                  │
│                                                                  │
│ .harness/                                                        │
│  ① 入口层     project.md, CONTRACT.md, config.json               │
│  ② 项目知识   profile.json, analysis/, memory/, (wiki/)            │
│  ③ 执行规范   roles/, prompts/, workflows/                       │
│  ④ 任务与证据 tasks/, tasks/<id>/runs/                           │
│  ⑤ 观测审计   logs/events.jsonl + 现有 run 证据                   │
│  ⑥ 扩展适配   extensions/, adapters/, runtime/                   │
└──────────────────────────────────────────────────────────────────┘
        ▲
        │ 运行入口：AGENTS.md / .opencode/agents + commands
        │ 执行器：OpenCode 的 subagent / 主会话
        ▼
    Host Agent (OpenCode)
```

### 1.1 当前各层的实际能力

| 层 | 现在有什么 | 现在缺什么 |
|---|---|---|
| 入口/契约 | `project.md`（模板）、`CONTRACT.md`、`config.json` | 项目专属上下文、规则优先级、机器可读事实 |
| 角色 | 9 个 `roles/*.md`，OpenCode 也有 `agents/harness-*.md`（`mode: subagent`） | 角色只有一句职责和通用约定；没有角色权限/上下文范围/角色元数据 |
| Workflow | 4 个 `workflows/*.md` 只是步骤说明 | 没有 machine metadata（需要哪些角色、产物、gate），也不可被工具校验 |
| Task | `task new / list / show / delegate / collect / accept / finish`；`task.json`；子任务有 handoff/result | 没有任务索引、没有 next/优先级/跨任务依赖；没有 subtask 的评审状态；状态变化没有审计事件 |
| 检查 | `check` 执行 config.gates，记录 `check.json`；`loop` 有轮次/停滞；`finish` 人工确认 | 没有整体可信的 project facts、没有记忆层；日志只存在单个任务的 runs 中 |
| 记忆 | 只有 `context.md`（当前任务的发现） | 没有跨任务的经验、决策、踩坑、知识索引 |
| 日志 | `tasks/<id>/runs/<run-id>/...`（单个任务的 run 证据） | 跨任务事件账本、日志查询/归档、事件级别审计 |
| 扩展 | 只有 `adapters/trae.md` | 没有扩展注册、wiki 等知识源接入 |

**这次不是推翻重做，而是给这 6 个能力补齐“机制层”。**

---

## 2. 改造后 `.harness` 目标目录（加法版）

`[保]` = 现有路径/文件完全保留；`[加]` = 新增；`[扩]` = 现有文件增加可选字段或内容。

```text
.harness/
├── CONTRACT.md                          [保] 可追加“阅读顺序/优先级”段落
├── project.md                           [保] 可把模板内容替换为项目专属摘要
├── config.json                          [扩] gates/loop 不变；可加 logging/prompts/extensions
├── manifest.json                        [保] 仍只记录受管 kit 文件
├── run.py                               [保]
├── runtime/harnesskit/*.py              [扩] 新增 analyze/memory/logs/task 子命令所需代码
├── versions/                            [加] 可选：项目数据 schema 版本（见 7）
│   └── state.json
├── backups/                             [保]
├── .lock/                               [保]
│
├── profile.json                         [加] 机器可读的 profile（方案 1）
├── analysis/                            [加] 方案 1 的静态分析
│   ├── index.json                       [加] topic→file/load_for/freshness
│   ├── overview.md
│   ├── architecture.md
│   ├── conventions.md
│   ├── quality.md
│   ├── ownership.md
│   ├── risks.md
│   ├── glossary.md
│   └── notes.md                         [加] 人工补充，不覆盖
│
├── roles/
│   ├── lead.md ... devops.md            [保] 现有 9 个角色 prompt
│   ├── index.json                       [加] 角色 registry（可选元数据）
│   ├── README.md                        [加] 角色如何被使用/扩展
│   └── custom/                          [加] 团队自定义角色（可选）
│
├── workflows/
│   ├── quick.md ... research.md         [保] 现有 workflow prompt
│   ├── index.json                       [加] workflow registry（roles/steps/artifacts/gates）
│   ├── README.md                        [加]
│   └── custom/                          [加] 自定义 workflow
│
├── prompts/                             [加] prompt 片段/任务文件模板
│   ├── README.md
│   ├── shared/
│   │   ├── evidence.md                  # “没有证据不算完成”
│   │   ├── reading-order.md             # 先读 project.md → analysis → 任务
│   │   └── scope-and-handoff.md
│   └── templates/
│       ├── task-brief.md
│       ├── task-plan.md
│       ├── task-context.md
│       ├── subtask-handoff.md
│       ├── subtask-result.md
│       ├── review.md
│       └── delivery.md
│
├── skills/                              [加] skill 注册表（真实 SKILL.md 在 .opencode/skills/）
│   ├── README.md
│   └── index.json                       # id → 实际路径 / description / roles / 来源
│
├── mcp/                                 [加] MCP 注册表（只放名字/角色/配置引用，不放密钥）
│   ├── README.md
│   └── index.json                       # server → config_ref / roles / enabled
│
├── tasks/                               [保] 现有结构不变
│   ├── index.json                       [加/派生] 任务总览：id/status/depends/next
│   └── <task-id>/
│       ├── task.json                    [扩] 加可选字段（见 4）
│       ├── brief.md  plan.md  context.md  delivery.md   [保]
│       ├── subtasks/<subtask-id>/
│       │   ├── handoff.md  result.md    [保]
│       │   └── review.md                [加/可选] 独立评审结论
│       └── runs/<run-id>/               [保] 运行证据仍在原地
│           ├── prompt.md worker.log worker.json
│           ├── gate-0.log ... check.json
│           └── run.json                 [加/可选] 汇总当前已有字段，不替代其他文件
│
├── memory/                              [加] 跨任务经验
│   ├── README.md
│   ├── index.json
│   ├── decisions/                       # ADR-0001-*.md
│   ├── lessons/                         # L-0001-*.md
│   └── inbox/                           # 候选，复核后才激活
│
├── logs/                                [加] 跨任务事件/审计
│   ├── README.md
│   ├── events.jsonl                     # append-only；现有 runs 不移动
│   └── archive/                         # 归档（后续）
│
├── wiki/                                [加/可选] repo-wiki 等生成的知识
│   ├── README.md
│   ├── index.json
│   ├── meta.json
│   └── pages/...
│
├── extensions/                          [加] 扩展注册
│   ├── index.json
│   └── repo-wiki/
│       ├── manifest.json
│       ├── config.json
│       └── state.json
│
└── adapters/                            [保] 如有需要可加扩展适配说明
    └── trae.md
```

### 2.1 特别强调：没有做的事

- `tasks/<id>/runs/` **不搬**到 `logs/`；`logs/` 只新增跨任务事件流。
- 不新增 `subtask.json`；**`task.json.subtasks` 仍是子任务的唯一事实源**，`handoff.md`/`result.md`（和可选 `review.md`）继续放同一个子任务目录。
- 不重命名 `roles/*.md` / `workflows/*.md`；新增 registry 只是元数据。
- 不把 `roles` 改成 `agents` 目录。
- 不把 `analysis/` 加入 `manifest.json` 的受管文件。
- 不改变现有命令的调用方式与返回值；新命令是新增子命令。

### 2.2 补漏：项目级 Skill 与 MCP 的真实落点（OpenCode）

上一版目标树漏了 `skill` 和 `mcp`。它们不是凭空放进 `.harness/` 就能生效：**OpenCode 有自己规定的位置**。正确做法是“`.harness/` 放注册/说明，宿主目录放生效文件”。

#### Skill（OpenCode 项目级）

官方自动发现的**项目级 skill** 路径是：

```text
.opencode/skills/
└── <skill-id>/
    ├── SKILL.md             # 必须叫 SKILL.md；ID = 目录名
    ├── references/…         # 可选
    └── scripts/…            # 可选
```

- 这是"项目级"：只对当前仓库生效。用户级在 `~/.config/opencode/skills/`，不是项目级的范围。
- 兼容路径 `.claude/skills`、`.agents/skills` 也会被发现；本 Harness 的 opencode-only 安装统一使用 `.opencode/skills/`，避免重复 ID 的优先级歧义。
- `.harness/skills/index.json` 只做**注册表/索引**：题目、description、实际 `SKILL.md` 路径、来源、可用角色/场景；不复制 SKILL.md。
- 不要把 harness 的 `roles/*.md`、`workflows/*.md` 当作 OpenCode skill：三者用途不同。
  - `roles/*.md`：角色的职责、边界、输出契约；
  - `workflows/*.md`：harness 工作流步骤；
  - `.opencode/skills/<id>/SKILL.md`：OpenCode 按描述按需加载的可复用专业流程。
- 如果想让 harness 目录本身存放 skill 源，需要在 `opencode.jsonc` / `.opencode/opencode.jsonc` 的 `skills` 数组里加入路径（如 `".harness/skills"`）；**默认推荐仍放在 `.opencode/skills` 的自动发现路径**，以免依赖启动目录和额外配置。

#### MCP（OpenCode 项目级）

OpenCode 的项目级 MCP 不在 `.harness/` 里的某个独立文件生效，而是写在项目配置：

```text
opencode.jsonc            # 或 .opencode/opencode.jsonc（二者都被支持）
```

里面的结构是：

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "context7": {
        "type": "remote",
        "url": "https://mcp.context7.com/mcp"
      },
      "playwright": {
        "type": "local",
        "command": ["npx", "-y", "@playwright/mcp"]
      }
    }
  }
}
```

- 项目级 MCP 加到项目 `opencode.jsonc` / `.opencode/opencode.jsonc` 的 `mcp.servers`；`opencode mcp add` 也是写这个"项目配置"（加 `--global` 才是用户级）。
- 现在这个 Vue 项目**还没有** `opencode.jsonc` 或 `.opencode/opencode.jsonc`；这是全新新增，不覆盖原有。
- 不要把 MCP 密钥写在 `.harness` 或仓库文件里；在配置中使用 `{env:NAME}`，把值放在本机环境。
- `.harness/mcp/index.json` 只是**声明/台账**：server 名、配置引用、是否启用、允许使用该 MCP 的角色；真正连接 OpenCode 仍以 `opencode.jsonc` 的 `mcp.servers` 为准。
- OpenCode 的 agent 权限（`agents.<id>.permissions`）可进一步限制哪些 subagent 能用哪些 MCP；第一版先在 `mcp/index.json` 记录建议角色，后续再自动生成权限规则。

#### 与现有 `.opencode/` 的关系

当前安装只有：

```text
.opencode/agents/harness-*.md       # 角色 subagent
.opencode/commands/harness-*.md     # /harness-quick 等
```

补上：

```text
.opencode/skills/<skill-id>/SKILL.md   [新增，OpenCode 自动发现]
opencode.jsonc 或 .opencode/opencode.jsonc   [新增/合并，mcp.servers]
```

目标树里 `.harness/skills/index.json`、`.harness/mcp/index.json` 是**harness 级注册表**，`.opencode/skills`、`opencode.jsonc` 是**host 级生效配置**；两组都要有，不能互相替代。

### 2.3 “内置” Skill 与 “内置” MCP：由 Harness 自带，不是只登记用户自备

这里明确：**starlink-harness 自己发布并安装一套 builtin skill 和 builtin MCP**；用户只需要 `init --tools opencode`，不用再去市场另装。

#### 2.3.1 内置 Skill

Kit 源码里维护：

```text
harnesskit/
└── builtin/
    └── skills/
        ├── harness-task-protocol/SKILL.md
        ├── harness-project-context/SKILL.md
        ├── harness-verification/SKILL.md
        ├── harness-subagent-handoff/SKILL.md
        ├── harness-code-review/SKILL.md
        └── harness-analyze-refresh/SKILL.md
```

`init --tools opencode` 把它们安装到 OpenCode 自动发现的项目级路径，并计入受管文件：

```text
.opencode/skills/
├── harness-task-protocol/SKILL.md
├── harness-project-context/SKILL.md
├── harness-verification/SKILL.md
├── harness-subagent-handoff/SKILL.md
├── harness-code-review/SKILL.md
└── harness-analyze-refresh/SKILL.md
```

同时 `.harness/skills/index.json` 写 `source: "builtin"`、版本、允许角色等：

```json
{
  "schema_version": 1,
  "skills": [
    {
      "id": "harness-verification",
      "path": ".opencode/skills/harness-verification/SKILL.md",
      "source": "builtin",
      "version": 1,
      "roles": ["qa", "reviewer"],
      "workflows": ["quick", "complex", "bugfix"]
    }
  ]
}
```

首版建议内置以下 6 个通用 skill（**不写死 Vue**）：

| Skill id | 用途 | 参考来源 |
|---|---|---|
| `harness-task-protocol` | 如何用现有 task 命令：new/brief/plan/context/delegate/check/loop/finish；何时可宣称完成 | starlink-harness 现有协议 + Superpowers「验证后再完成」 |
| `harness-project-context` | 按 `project.md → profile.json → 相关 analysis` 的顺序读项目；区分 verified/inferred/unknown；不读整库 | Agent OS discover/inject；GSD 的新鲜上下文 |
| `harness-verification` | 交付前必须跑哪些 gate，证据放哪，禁止用“应该通过”代替结果；参考 `check.json` | Superpowers verification-before-completion；GSD VERIFICATION |
| `harness-subagent-handoff` | 如何写 `subtask` 的 handoff/result；scope、依赖、最小上下文、可选 review | Superpowers fresh subagent/reviewer；BMAD/ECC role + handoff |
| `harness-code-review` | read-only 独立审查：正确性、回归、安全、缺失测试；引用 `conventions.md` | Superpowers review checklist |
| `harness-analyze-refresh` | 何时用 `analyze --refresh`，怎样看 stale/unknown/gap，不得编造项目事实 | Agent OS discover standards；Spec Kit converge |

后续阶段再加 `harness-memory-recall`、`harness-repo-wiki-query` 等；它们同样由 kit 发布、按需安装。

约束：

- 内置 skill 的文件进入 `manifest.json` 的受管列表；升级会更新。用户要改应新建自定义 skill（`.opencode/skills/<custom-id>/SKILL.md`）而不是改受管文件。
- 内置 skill 的 ID 以 `harness-` 前缀命名，避开用户自有 skill。
- 三个概念不变：`roles/*.md` 是角色，`workflows/*.md` 是 harness 工作流，`.opencode/skills/*/SKILL.md` 是 OpenCode 可按需加载的 skill；彼此引用但不互相替代。
- 只装 opencode 时生成 `.opencode/skills`；如果以后装 Claude/Codex，由 adapter 生成到各自路径（或使用其 skills 配置）。

#### 2.3.2 内置 MCP：Harness Core MCP Server

“内置 MCP”首先指 **Harness 自己实现、随 kit 发布的本地 stdio MCP server**，而不是只给一个外部 server 模板。

- 源码/安装位置：
  ```text
  .harness/runtime/harnesskit/mcp_server.py   # 或拆成 mcp/ 子包，纯标准库
  ```
- 入口：`python3 .harness/run.py mcp-server`（新增子命令，stdio JSON-RPC；不需要额外依赖）。  
  它调用与 CLI 相同的 `tasks.py` / storage / analysis 模块，**不复制第二套业务逻辑**。
- 由 `init` 在项目配置写本地 MCP 条目（当前项目无配置，新建即可；已有则合并并备份）：
  ```jsonc
  {
    "$schema": "https://opencode.ai/config.json",
    "mcp": {
      "servers": {
        "harness": {
          "type": "local",
          "command": ["python3", ".harness/run.py", "mcp-server"],
          "cwd": "."
        }
      }
    }
  }
  ```
  （配置文件用项目现有的 `opencode.jsonc` 或 `.opencode/opencode.jsonc`；没有就选一种新建，不并存两份。）
- `.harness/mcp/index.json` 记录 `source: "builtin"`、路径/入口、可暴露的工具、允许角色：
  ```json
  {
    "schema_version": 1,
    "servers": {
      "harness": {
        "source": "builtin",
        "transport": "stdio",
        "entry": ".harness/run.py mcp-server",
        "roles": ["lead", "architect", "qa", "reviewer"],
        "enabled": true
      }
    }
  }
  ```
- **首版 MCP 工具（建议先只读）**：
  - `harness_status()` — kit/project 版本、drift、gate 状态、analysis stale；
  - `harness_project_profile_get()` — profile 摘要/facts（可限制大小）；
  - `harness_analysis_get({topic})` — 按 topic 读取 `analysis/*.md` 或 index；
  - `harness_task_list({status})` / `harness_task_get({id})` / `harness_task_next()`；
  - `harness_workflow_list()` / `harness_role_list()`；
  - 后续：`harness_memory_search({query})`、`harness_logs_tail({task_id})`。
- **写操作先不暴露成 MCP 工具**（先通过显式 `run.py task ...` 命令），避免 agent 通过自动工具误改任务状态；后续可以按角色权限逐步开放 `harness_task_create` 等。
- 这个 MCP 只有本地 stdio，不发网络请求；文件读写仍走现有 `storage.safe` 边界检查。
- 除 builtin `harness` server 外，可以带**可选 MCP 预设的 catalog**（不是默认启用）：
  - `context7`（查第三方库文档）、`playwright`（浏览器/E2E）等；
  - 放在 `.harness/mcp/index.json` 的 `presets` 中，标 `disabled: true`；
  - init 不自动联网、不索取密钥；用户启用后自己配 `{env:NAME}`；
  - 这些是"内置预设/模板"，不是无需授权的默认外部连接。

**内置 skill 与内置 MCP 的关系**：内置 skill 教 agent 何时、按什么证据读取/操作；内置 MCP 提供结构化的读取工具，避免每次用 shell 拼命令。CLI 永远可用，MCP 是额外入口不是唯一入口。

---

## 3. 各能力如何加在这一壳子上

### 3.1 Task 管理

**现有**：`task.json` 是状态源，`task new` 建 `ready`、`delegate` 建子任务、`collect` 收结果、`check` 跑 gates、`loop` 反复 worker→gate、`finish` 人工验收。

**新增（均可选）**：

1. `tasks/index.json`（派生、可重建，不手改）  
   汇总 `id / title / kind / status / depends_on / updated_at / review_needed`，供 `task list / next` 和 doctor 使用。
2. `task.json` 可选字段：
   ```json
   {
     "depends_on": ["other-task-id"],
     "priority": "normal",
     "tags": ["frontend"],
     "workflow": {"id": "quick", "version": 1},
     "source": "issue#12",
     "blocked_reason": "",
     "updated_at": "..."
   }
   ```
   - `kind` 继续保留；`workflow.id` 不填时默认为 `kind`；
   - `depends_on` 只表示跨 task 的依赖，**不替换**现有 `subtasks[*].dependencies`；
   - `acceptance` 现有字符串数组继续有效；验证命令继续在 `config.json.gates` 和 `check` 中体现。
3. `subtasks` 对象可加可选字段：`requires_review`、`reviewed_at`、`review_hash`、`collected_at`；不新增另一个 subtask JSON 文件，数据继续保留在 `task.json.subtasks`。
4. 新命令（后续）：`task next`（按依赖 + priority）、`task graph`（可选）、`task archive`（可选）。
5. 现有命令返回值只追加新字段，不删旧字段。

**借用**：Task Master 的 JSON 任务/依赖/next 结构；BMAD Ticket Tree 的 after/covers/status；Spec Kitty 的机器可读 manifest；GSD 的 summary/verification 证据。  
**不引入**：多层级 epic / initiative / 独立 Tickets 目录（这些可以先只存在于 `analysis` 的建议里）。

### 3.2 记忆管理

**现状**：只有 `tasks/<id>/context.md`（当前任务的上下文），没有跨任务经验。

**新增**：

```text
memory/
├── README.md
├── index.json             # id/type/title/path/status/tags/paths/source_task/last_verified
├── decisions/ADR-*.md
├── lessons/L-*.md
└── inbox/                 # 候选记忆
```

- `index.json` 是机器索引；正文 Markdown 保持可读：
  - `decisions/ADR-0001-use-pinia-for-session.md`
  - `lessons/L-0001-pnpm-lint-is-not-a-gate.md`
- 每条记忆最小字段：Context / 结论 / 为什么 / 怎么应用 / Evidence（文件、任务 id、命令、日期）。
- **状态**：`candidate`（inbox）→ `active` → `stale` / `superseded`。旧记忆永不物理删除，用 `superseded_by` 链。
- **来源**：
  - `task finish` 时可追加候选 lesson（不自动相信）；
  - bugfix 的根因、决策变更也可沉淀；
  - `analyze --refresh` 只更新 `analysis`，不自动写 memory。
- **读取**：按当前 task tags / 修改路径匹配，取最相关的 top-N 摘要+ID；不要全量加载。
- **过期**：引用的文件/输入 `input_digest` 变更，标记 stale，并要求复核。
- 现有 `context.md` 不废弃：它仍是**当前任务的短期工作记忆**。

**借用**：Compound 的 `docs/solutions`、ECC Memory Vault 的“记忆非事实”、GSD `threads`、Spec Kitty retro/charter。

### 3.3 日志管理

**现状**：每个 `tasks/<id>/runs/<run-id>/` 有 prompt、worker/gate 日志和 check.json——**这些保留，路径和内容格式不动**。

**新增**：

```text
logs/
├── README.md
├── events.jsonl           # append-only，一行一个 JSON 事件
└── archive/               # 后续轮转归档
```

`events.jsonl` 记录跨任务事件，如：

```json
{"event":"task.created","at":"...","task_id":"...","actor":"human"}
{"event":"task.delegated","at":"...","task_id":"...","subtask_id":"backend-a1b2c3d4"}
{"event":"check.finished","at":"...","task_id":"...","run_id":"...","ok":false}
{"event":"memory.proposed","at":"...","memory_id":"L-0001"}
```

- 事件只记元数据（id、状态、计时、run 指针、错误摘要）；**不存密钥/全文 prompt**。
- 现有 `run` 文件仍是指针的最终证据；check/loop/finish 启动/结束时追加事件。
- 新命令（后续）：`logs tail [--task ...]`、`logs summary`。
- 后续可选：`logging` 配置（保留天数/最大大小）+ archive；不强制现在做。
- 不加 `logs/runs/` 的副本——避免**双写**和目录冲突。

**借用**：LongHorizon 的 `events.jsonl` / 证据链，LoopForge 的 node artifact，GSD 的状态与验证分离。

### 3.4 Workflow

**现状**：`workflows/quick.md` 等是主 Agent 的步骤说明；`task.kind` 即工作流名称。

**新增**：`.harness/workflows/index.json`（只加元数据，不替换原 md）：

```json
{
  "schema_version": 1,
  "workflows": {
    "quick": {
      "prompt": "quick.md",
      "title": "快速研发",
      "when": "小范围、可快速验证的改动",
      "roles": ["lead", "frontend", "qa", "reviewer"],
      "required_artifacts": ["plan.md", "context.md", "delivery.md"],
      "required_gates": ["typecheck", "lint"],
      "subagent_policy": {"allowed": true, "required": false, "review_required": true},
      "version": 1
    }
  }
}
```

- `required_gates` 引用 `config.json.gates[].name`；`roles` 必须存在于 `roles/index.json`；`doctor` 校验引用。
- `workflows/*.md` 仍是实际要读/执行的 prompt 文本；JSON 是机器约束，不是第二份 prompt。
- `workflows/custom/` 可放自定义工作流；鼓励给出 `index.json` 注册或让 `doctor` 提示未注册。
- `task.json.workflow = {"id": ..., "version": ...}` 记录创建时的 workflow；旧 task 缺省用 `kind`。
- 后续可以让 `loop`/`next`/`doctor` 使用这些 metadata，但不要求第一天就有执行引擎。

**借用**：Spec Kit 的 workflow/extension/preset；OpenSpec 的 change 文档；BMAD 的 stage artifact；LoopForge 的 Script/Human gate；Superpowers 的 TDD/verify。

### 3.5 SubAgent

**现状**：
- `.harness/roles/*.md` 给角色职责；
- `.opencode/agents/harness-*.md` 是 OpenCode 子 Agent 定义（`mode: subagent`）；
- `task delegate` 只生成 `handoff.md`，不自动启动另一个 Agent；
- `task collect` 只验证 result 非空、依赖已收集。

**新增（仍然 additive）**：

1. `roles/index.json`：角色元数据（见 3.6）。
2. `task.json.subtasks` 可加 `requires_review`、`reviewed_at`、`review_hash` 等字段。
3. 子任务目录增加可选 `review.md`，由 read-only reviewer 写；当 `requires_review: true` 时，`collect` 才允许。
4. `handoff.md` 继续是唯一子任务输入；`result.md` 继续是唯一子任务输出；不新增 `subtask.json`。
5. `subtask.scope` / `dependencies` 继续现有语义；不改变 `task delegate --scope` 的命令行参数。
6. 后续可加 `agent` 元数据（host/model/session_ref）到 subtask 做追踪；不强制。
7. 是否真正启动子 Agent 仍由 host 能力决定（OpenCode 的 agent 工具/子 Agent 按钮等），Harness 只做契约、文件、状态与证据；不宣称自动调度。

**借用**：Superpowers 的 fresh-context implementer + fresh reviewer；BMAD/ECC 的 role-scoped agents；Spec Kitty 的 work package scope/lane；LoopForge 的 role 定义。

### 3.6 角色 / 角色 Prompt

**现状**：`roles/*.md` 内容很短（职责 + 通用输入输出），`.opencode/agents/harness-*.md` 也是简短 persona；内部执行机制是：主 Agent 读取 workflow → 按角色读 `roles/*.md` / 由 subagent 执行 → 产出 handoff/result → check/finish。

**新增**：

1. `roles/index.json`：角色元数据，**不替代**现有 `roles/*.md`。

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
         "review_required": true
       }
     }
   }
   ```

   - `context_topics` 对应 `analysis/index.json` / `profile.json.documents[].load_for`；
   - `write_scope_from` 只是**协作约定**，不是安全隔离；
   - `mode: "subagent"` 与现有 `.opencode/agents` 语义一致；`lead` 等可设 primary。
2. `roles/custom/*.md`：自定义角色（增量，不替换内置角色）；`roles/index.json` 可以引用它或让核心按目录扫描。
3. `prompts/shared/*.md`：所有角色共享的硬约束（先读项目上下文、证据优先、未知、范围、交接格式）。
4. `prompts/templates/*.md`：`task new/delegate` 初始化的 `brief.md`、`plan.md`、`context.md`、`handoff.md`、`result.md`、`review.md`、`delivery.md` 模板。现有默认模板保留；新文件代表可定制版本。
5. **Prompt 组装规则**（不把全文塞给角色）：
   ```text
   CONTRACT.md / shared/
   → roles/<role>.md
   → workflow instructions
   → project.md + 角色需要的那几篇 analysis
   → task brief / acceptance / context 的相关片段
   → memory 搜索结果 top-N（带 id）
   ```
   实际 prompt 仍保存到现有 `tasks/<id>/runs/<run-id>/prompt.md`。
6. 可以在角色 prompt 中新增“必读文件/上下文来源/完成前 checklist”，但不重复 `analysis` 的完整内容；让角色按 `context_topics` 自己读。
7. 现有 `.opencode/agents/harness-*.md` 仍由 kit 生成；未来只增补 `README`/指向即可。

**借用**：Agent OS 的 Discover Standards + 按需 inject；BMAD roles；ECC skills/agent 分离；Spec Kit constitution；Superpowers reviewing checklist；GSD context slicing。

### 3.7 项目分析（plan 1，作为壳子的输入层）

保留 plan 1 的方案，在目标树中新增：

```text
profile.json
analysis/{index.json,overview,architecture,conventions,quality,ownership,risks,glossary,notes}.md
```

- `profile.json` 机器事实：stacks、runtime、commands、gates、modules、facts(evidence/confidence)。
- `analysis/*.md` 人读；由 `analyze` 生成；`notes.md` 人工区不覆盖。
- `project.md` 是索引入口；`analysis` 内容不改现有 `CONTRACT.md`。
- 每次 `analyze --refresh` 有 `input_digest`，可检查 stale。
- 它**不是** task/memory/log，而是给角色 prompt 和 workflow 提供上下文。  
  角色只读自己 `context_topics` 对应的部分。

### 3.8 repo-wiki / 扩展（预留）

**新增 `extensions/` 与可选 `wiki/`**：

```text
extensions/
├── index.json                 # enabled + version + capabilities
└── repo-wiki/
    ├── manifest.json          # id/version/api_version/capabilities
    ├── config.json            # source_root/output/refresh
    └── state.json             # last run / status

wiki/
├── index.json                 # pages + source_paths + stale
├── meta.json                  # generator, source_commit, input_digest, generated_at
└── pages/{architecture,modules,flows,concepts}/...
```

- `wiki/` 是可选派生知识层，与 `analysis` / `memory` 分开：
  - `analysis`：确定性的项目事实与规范；
  - `memory`：从工作中沉淀的长期经验/决策；
  - `wiki`：repo-wiki 等工具生成的架构叙事，可能不精确，必须带来源；可重新生成。
- 扩展接口声明 `capabilities`：`wiki`、`memory`、`analyze`、`workflow`、`prompt`、`gate` 等；`extensions/index.json` 启用。
- 外部 repo-wiki 若已有自己的目录（如 `.repo-wiki/`），不移动它；通过 extension 的 `config.json` 指向它，构建 `wiki/index.json` 映射。
- `doctor` 检查 wiki 的 `input_digest` / source_commit 是否 stale。
- 未来可以加 issue tracker / CI bridge / code search 等，都只放 `extensions/`；**不修改核心任务目录**。
- 注意安全：扩展代码不自动执行，需显式启用、只装可信源；是否读 wiki 由 `load_for` 控制。

---

## 4. 工作流全貌（从 init 到 finish 的壳子生命周期）

```text
init
  ├─ 复制/更新 existing harness 文件（保持兼容）
  └─ analyze → profile.json + analysis/ + project.md 摘要
                        │
task new ───────────────┼─→ tasks/<id>/task.json + brief/plan/context
   │                    │
   ├─ task delegate ────→ subtasks/<id>/{handoff.md,result.md[,review.md]}
   │                       + task.json.subtasks 状态
   ├─ 执行（主 Agent / OpenCode subagent，按 roles + workflow）
   ├─ check / loop ─────→ 现有 tasks/<id>/runs/<run-id>/ + logs/events.jsonl
   ├─ collect ──────────→ 更新 task.json.subtasks；可选 review
   ├─ task finish ──────→ delivery.md；可写 memory/inbox 候选
   └─ logs.events ...   持续记录；analyze --refresh 检测项目事实 stale
```

**数据流向**：

```text
profile / analysis ─────→ role & workflow prompt ─────→ task execution
        ▲                                               │
        │ input_digest                                 ├─ logs/events.jsonl
        │                                              ├─ tasks/<id>/runs
        └──── analyze --refresh ←── 代码/配置变化       └─ memory（候选→active）
```

---

## 5. 新命令（全是追加，不改变旧命令）

| 命令 | 归属 | 作用 |
|---|---|---|
| `harness analyze [--refresh] [--dry-run]` | plan 1 | 生成/更新 `profile.json`、`analysis/` |
| `task next` | task | 按 dependencies/status/priority 推荐下一任务 |
| `task graph`（可选） | task | 输出依赖关系 |
| `memory list/search/add/approve`（后续） | memory | 查/添加/复核 memory |
| `logs tail/summary`（后续） | logs | 查看事件账本 |
| `workflow list/show`（后续） | workflow | 查看 registry 与验证结果 |
| `extension list/enable`（后续） | extensions | 管理 wiki 等扩展 |
| 原 `task new/list/show/delegate/collect/accept/finish`、`check`、`loop`、`status`、`doctor`、`init`、`upgrade`、`scan`、`restore` | 已有 | 含义与参数保持不变 |

---

## 6. 分阶段落地

### 阶段 A（先把壳子扩好，且不破坏 v0.3.1）

- `profile.json` + `analysis/`（方案 1）；
- `tasks/index.json` 生成；
- `roles/index.json`、`workflows/index.json`（metadata only）；
- `logs/events.jsonl`（先记录 task/check/loop 状态事件）；
- `memory/README.md` + `memory/index.json` 空骨架（不启用自动召回）；
- `prompts/README.md` + `prompts/shared` + `prompts/templates`（先只读模板）；
- `skills/index.json`、`mcp/index.json` 注册表；`.opencode/skills/` 与 `opencode.jsonc` 按需新增/合并（不覆盖已有配置）；
- kit 自带的 builtin skills（`harness-*`）由 `init --tools opencode` 安装到 `.opencode/skills/`；内置 `harness` MCP server（纯 stdlib stdio）由 `run.py mcp-server` 启动，并在项目 opencode 配置里注册；
- `doctor` 增加：无 gate、无测试、profile stale、缺少 registry。
- 现有 `.harness/*` 路径与数据完全保留。

### 阶段 B

- `task next` / `task graph`；
- 子任务 `requires_review` + `review.md` + collect 门禁；
- memory CLI 与 task finish 的候选记忆；
- prompt 组装读取 `roles.index.context_topics`；
- 日志轮转与 `logs tail`。

### 阶段 C

- `extensions/index.json` + `wiki/` + repo-wiki adapter；
- 后续的 workflow 执行引擎 / worktree subagents（需要 host 支持，独立做）。

---

## 7. 关键约定 / 防回退清单

- 任何新增数据不得复制状态：`task.json` = task source；`run` 仍在 tasks/**/runs；`roles/*.md` 是 role prompt；`workflows/*.md` 是 workflow prompt。
- `tasks/index.json` = 可重建的派生；**不可手写**。
- `manifest.json` 只负责受管 kit 文件；**不要**把 `analysis/`、`memory/`、`logs/`、`wiki/`、`extensions/` 塞进去。
- 新字段都为 optional；缺失时按默认值：
  - `workflow` 缺席 → `kind`；
  - `depends_on` 缺席 → `[]`；
  - `roles/index.json` 缺席 → 由现有 `roles/*.md` 推断/跳过 meta；
  - `logs/events.jsonl` 缺席 → 不影响原命令。
- 新增 JSON 都带 `schema_version`；写前先备份；失败时回滚（已有 backup/restore 机制可复用）。
- 读路径、写路径和 extension 路径都要防 symlink/越界（沿用现有 storage.safe）。
- `doctor` 只报告，不擅改项目。

---

## 8. 验收（按用户要求：加法、壳子完整）

1. 升级到新版本后，根目录/既有 `.harness` 文件路径均不变；旧 task 数据还可以继续 `show/check/finish`。
2. 不跑任何新功能时，旧 workflow/role/task 流程仍然可用；`status` drift 不因新增分析文件而报错。
3. 新功能只添加：`profile.json`、`analysis/`、`roles/index.json`、`workflows/index.json`、`tasks/index.json`、`logs/events.jsonl`、`memory/`、`prompts/`、`skills/index.json`、`mcp/index.json`；宿主侧新增 `.opencode/skills/**/SKILL.md` 和（按需）`opencode.jsonc` / `.opencode/opencode.jsonc`。
4. `task delegate`/`collect` 的现有命令仍可运行；`review.md` 只有在 `requires_review` 时才影响 collect。
5. 现有 `tasks/<id>/runs/<run-id>/` 文件一个都不移动/不改名。
6. 运行 `doctor` 能清楚说明：哪些现有 gate 未验证、profile/analysis 是否 stale、是否有缺失的 role/workflow 引用。
7. 这一版不改现有 `.opencode/commands/harness-*.md` 的调用方式；只可在 `init` 时多生成/更新其提示（增量）。

> 如继续实施，我建议先只做阶段 A；因为阶段 A 全部是“加法”且不改现有行为，风险最低。
