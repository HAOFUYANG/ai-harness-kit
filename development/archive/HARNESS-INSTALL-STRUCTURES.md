# 这些 Harness 安装到业务仓库后的目录结构

> 核对日期：2026-12-18。依据各项目官方 README / 文档与（starlink-harness、Spec Kitty、Agent OS、OpenSpec、GSD、Compound 等）实际文件结构。
> 说明：不同版本和不同工具集成（Claude Code / Codex / OpenCode / Cursor 等）会略改路径；下面是安装后**项目根目录**的主形态。`~` 表示用户目录，不是业务仓库。

## 一张总表

| 项目 | 业务仓库里新增的核心目录 / 文件 |
|---|---|
| **starlink-harness** | `.harness/` + `CLAUDE.md`、`AGENTS.md`、`.claude/`、`.agents/skills/`、`.opencode/` |
| **Spec Kit** | `.specify/` + `specs/<feature>/` + 各工具的 skill/命令目录（如 `.claude/skills/speckit-*`、`.agents/skills/speckit-*`） |
| **OpenSpec** | `openspec/`；项目级 skills 装在 `.agents/skills/openspec-*`（默认是全局 `~/.agents/skills/`） |
| **BMAD-METHOD v7** | `_bmad/` + `_bmad-output/` + `.claude/skills/bmad-*` 或 `.agents/skills/bmad-*` 等 |
| **GSD Core** | `.planning/` + 本地安装时 `.claude/commands`、`.claude/agents`、hooks 等 |
| **Spec Kitty** | `.kittify/` + `kitty-specs/` + `.worktrees/` + 各 agent 的 commands 目录 |
| **Task Master** | `.taskmaster/` |
| **Superpowers** | 不建立脚手架目录；插件装到 agent 宿主。使用后在 `docs/superpowers/specs/` 和 `docs/superpowers/plans/` 写文档 |
| **Compound Engineering** | 插件装到 agent 宿主；`/ce-setup` 后 `.compound-engineering/config.yaml`；使用后 `docs/plans/`、`docs/solutions/` |
| **ECC** | 不是单一目录脚手架；装到各 harness 的 `.claude/`、`.agents/` 等；运行时用 `.ecc/memory/`、`.claude/plans/` |
| **Agent OS** | 仓库内 `agent-os/{standards,specs,product}/` + `.claude/commands/agent-os/`；用户目录另有 `~/agent-os/` 基础安装 |
| **LoopForge** | 基本不改业务仓库目录；它是独立自托管平台（Docker + MySQL），任务状态主要在数据库/UI |

---

## 1. starlink-harness（本次参考的基线）

实际 `init --tools claude codex opencode trae` 的 dry-run 结果确认：

```text
your-project/
├── AGENTS.md                         # Codex/通用入口（追加受管区块）
├── CLAUDE.md                         # Claude Code 入口
├── .claude/
│   ├── agents/harness-*.md           # 9 个角色
│   └── commands/harness-{quick,complex,bugfix,research}.md
├── .agents/
│   └── skills/harness-{quick,complex,bugfix,research}/SKILL.md
├── .opencode/
│   ├── agents/harness-*.md
│   └── commands/harness-*.md
└── .harness/
    ├── CONTRACT.md                   # 通用工程契约
    ├── project.md                    # 项目上下文（人工填）
    ├── config.json                   # gates / loop 配置
    ├── manifest.json                 # kit 版本 + 受管文件哈希
    ├── run.py                        # 项目内入口
    ├── adapters/trae.md              # TRAE 显式 Rules 接入说明
    ├── runtime/harnesskit/*.py       # 随项目携带的 runtime
    ├── roles/*.md                    # 9 个角色协议
    ├── workflows/*.md                # quick/complex/bugfix/research
    ├── backups/                      # 升级/恢复快照（建议 gitignore）
    ├── tasks/<task-id>/
    │   ├── brief.md
    │   ├── plan.md
    │   ├── context.md
    │   ├── task.json                 # 状态、验收、子任务、last_check
    │   ├── delivery.md               # task finish 之后写入
    │   ├── subtasks/<child-id>/
    │   │   ├── handoff.md
    │   │   └── result.md
    │   └── runs/<run-id>/
    │       ├── prompt.md  worker.log  worker.json
    │       ├── gate-N.log  check.json
    └── .lock/                         # 运行期独占锁（gitignore）
```

典型“任务记忆”就是 `.harness/tasks/<task-id>/`；`task.json` 记状态，`brief/plan/context` 记上下文，`runs/` 记证据。

---

## 2. GitHub Spec Kit

```text
your-project/
├── .specify/
│   ├── memory/constitution.md        # 项目原则
│   ├── scripts/{bash,powershell,python}/  # 只装所选的一种
│   ├── templates/                    # spec/plan/tasks 模板等
│   ├── extensions/                   # 扩展安装目录
│   ├── workflows/                    # 工作流定义；runs/<run-id>/ 下是 state.json、inputs.json、log.jsonl
│   └── feature.json                  # 当前 feature 目录指针
├── specs/
│   └── 001-<feature>/
│       ├── spec.md                   # What & why
│       ├── plan.md                   # 技术设计
│       ├── tasks.md                  # 有序任务 + `- [ ]` / `- [x]` 进度
│       └── checklists/               # 需求质量 checklist
├── .claude/skills/speckit-*/SKILL.md # 选 Claude Code 时
├── .agents/skills/speckit-*/SKILL.md # 选 Codex 时
└── .opencode/commands/...            # 选 OpenCode 时（以及其他 integration 各自的目录）
```

- `specify init` 生成 `.specify/` 与选定的 integration 文件；`specs/<feature>/` 在 `speckit-specify` / `speckit-plan` / `speckit-tasks` 时生成。
- `.specify/workflows/runs/` 是工作流运行状态（可恢复），与 `specs/` 的业务任务文档分开。
- bugfix / assess 扩展会把报告放到 `.specify/bugs/<slug>/`、`.specify/assessments/<slug>/`。

---

## 3. OpenSpec

```text
your-project/
├── openspec/
│   ├── config.yaml                   # 项目设置 + 给 AI 的 context / rules
│   ├── specs/                        # 已确认的 specs（按 capability 组织）
│   └── changes/
│       ├── add-dark-mode/
│       │   ├── proposal.md           # 为什么改、改什么
│       │   ├── design.md             # 技术方案
│       │   ├── tasks.md              # 实施 checklist（进度就在复选框）
│       │   └── specs/...             # 本次的 delta spec
│       └── archive/                  # 已完成并归档的 change
├── .agents/skills/openspec-*/        # 只在 --scope project 时；默认 skills 在 ~/.agents/skills/
└── .claude/skills/openspec-*         # 工具自己的目录（链接/复制）
```

- **默认** `openspec init` 把 skills 装到 `~/.agents/skills/`，仓库里只新增 `openspec/`；要让 teammates/CI 也拿到 skill，用 `--scope project`。
- 早期版本的 `.claude/commands/openspec/`、`CLAUDE.md`/`AGENTS.md` marker block 会被新版 init 清理。
- 官方明确：**进度在 `tasks.md` 的 checkbox 里，没有隐藏状态**。

---

## 4. BMAD-METHOD v7

```text
your-project/
├── _bmad/                            # 项目配置、定制、安装的模块等
│   ├── config.toml                   # setup 写入的项目默认配置
│   ├── custom/
│   │   ├── config.toml               # 团队覆盖（提交）
│   │   ├── config.user.toml          # 个人覆盖（gitignore）
│   │   └── ...
│   └── ...
├── _bmad-output/                     # 默认的 ticket tree / 规划产出
│   └── initiative-<slug>/
│       ├── initiative-<slug>.md
│       ├── prd-<slug>/  ux-<system>/  arch-<spine>/
│       └── tickets/
│           ├── tickets.toml          # 条目、依赖 after、covers、verify、hitl、risk
│           └── epic-<slug>/
│               ├── epic-<slug>.md
│               └── tickets/
│                   ├── tickets.toml
│                   ├── story-<slug>.md
│                   ├── story-<slug>-plan.md   # 本地 build plan，frontmatter 里有 status
│                   └── story-<slug>-retrospective.md
├── .claude/skills/bmad-*/SKILL.md    # Claude Code 安装时（Cursor 等是 .agents/skills/）
└── .agents/skills/bmad-*/SKILL.md    # Cursor/Windsurf/Codex 等按安装器目标
```

- Ticket Tree 的 `tickets.toml` 和每张 story / plan 文件都是仓库内持久状态。
- v6 的 `_bmad-output/planning-artifacts/`、`implementation-artifacts/`（`epics.md`、`sprint-status.yaml`）是旧布局；v7 改成了上面的 ticket tree。
- 例如：`bmad-code-review` 把发现追加到 `story-*-plan.md` 的 `## Code Review`；`tickets.py` 命令管理状态。

---

## 5. GSD Core

```text
your-project/
├── .planning/
│   ├── PROJECT.md  REQUIREMENTS.md  ROADMAP.md  STATE.md  config.json
│   ├── continue-here.md              # /gsd-pause-work 写的跨会话 handoff
│   ├── research/  codebase/  todos/  threads/ ...
│   └── phases/
│       └── 01-authentication/
│           ├── 01-CONTEXT.md
│           ├── 01-DISCUSSION-LOG.md
│           ├── 01-RESEARCH.md
│           ├── 01-01-PLAN.md         # 原子执行计划（<task> 带验收条件）
│           ├── 01-02-PLAN.md
│           ├── 01-01-SUMMARY.md      # 执行后写入
│           ├── 01-02-SUMMARY.md
│           ├── 01-VERIFICATION.md
│           └── 01-UAT.md
└── .claude/                          # 本地（--local）安装时写入 commands / agents /
                                      # workflows / templates；settings.json 也会被写入 hooks、权限
```

- 安装分 **global（用户目录，推荐）** 与 **local（当前项目）**；只有 local 安装才把 GSD 的 commands/agents 写进仓库。
- `.planning/` 不是安装器立即生成，通常是 `/gsd-new-project` 后生成。
- `--local` 的 commands/agents 具体路径因 runtime 而异；上例是 Claude Code 的形态。

---

## 6. Spec Kitty

```text
your-project/
├── .kittify/
│   ├── templates/{spec,plan,tasks,task-prompt}-template.md
│   ├── missions/{software-dev,research,documentation}/mission.yaml
│   └── charter/charter.md
├── kitty-specs/
│   └── 001-user-authentication/
│       ├── meta.json
│       ├── spec.md  plan.md  research.md
│       ├── tasks.md                  # 任务清单
│       ├── wps.yaml                  # 机读 work-package manifest
│       ├── data-model.md
│       ├── checklists/requirements.md
│       └── tasks/
│           ├── WP01-setup.md         # 每个 WP 一个 prompt / 文件
│           ├── WP02-api.md
│           └── WP03-frontend.md
├── .worktrees/
│   ├── 014-documentation-lane-a/
│   └── 014-documentation-lane-b/
└── .claude/commands/spec-kitty.*.md  # 以及 .cursor/ .gemini/ 等各工具的命令目录
```

- `.worktrees/` 每个执行 lane 一个隔离 git worktree。
- WP 的 lane / review / accept / merge 状态与 `wps.yaml`、`meta.json` 一起作为任务治理状态。

---

## 7. Task Master

```text
your-project/
└── .taskmaster/
    ├── config.json                    # 旧名 .taskmasterconfig
    ├── tasks/
    │   ├── tasks.json                 # task id/title/description/status/dependencies/
    │   │                              # priority/details/testStrategy/subtasks/metadata
    │   └── task-1.txt  task-2.txt     # 每个任务的文本版（可选）
    ├── docs/prd.txt
    ├── reports/task-complexity-report.json
    └── templates/example_prd.txt
```

- 安装/初始化还可能按 `--rules` 给 `CLAUDE.md`、Cursor rules 等写规则提示；但**任务状态的核心就是 `.taskmaster/tasks/tasks.json`**。
- 不需要业务代码做任何约定，任务内容与依赖都在这个 JSON 里。

---

## 8. Superpowers

```text
# 安装阶段
# 通过 Claude Code / Codex / OpenCode / Cursor 等的 plugin marketplace
# 或把 skill 装到各自全局目录。不会在仓库里生成 .superpowers/ 之类的脚手架。

your-project/
└── docs/superpowers/                  # 使用 skill 之后才会出现
    ├── specs/YYYY-MM-DD-<topic>-design.md
    └── plans/YYYY-MM-DD-<feature>.md  # 带 `- [ ]` 步骤的 implementation plan
```

- 安装是**插件级**（agent host 的插件目录），不是项目级文件复制。
- 项目里的持久化内容主要是 it 写出的 design doc / plan；没有统一的跨会话任务状态表。

---

## 9. Compound Engineering

```text
your-project/
├── .compound-engineering/
│   └── config.yaml                    # /ce-setup 时生成
├── docs/
│   ├── plans/YYYY-MM-DD-HHMM-<type>-<name>-plan.md
│   └── solutions/                     # /ce-compound 后写入的知识库
└── docs/product/...                   # 可选输入（PRD 等）
```

- 安装是 agent host 的 plugin（14 个 host，Claude Code / Codex 等）；不是仓库脚手架复制。
- 默认 artifact 根可改，文档说 `docs/plans/`、`docs/solutions/` 是默认位置，可用 `docs_root` 整体搬迁。
- plan 里有 `U1...` 单元编号；**执行时 plan 正文只读**，进度更多在 git commits / 外部 task tracker。

---

## 10. ECC（Everything Claude Code / Agent Harness OS）

```text
# 安装是"按 harness 装组件"，不是单一 project scaffold。
your-project/
├── .claude/
│   ├── agents/  skills/  commands/  rules/ecc/
│   ├── plans/*.plan.md                # /ecc:plan 的计划文件（Plan Canvas 读它）
│   └── settings.json                  # 可选 hooks 注册
├── .agents/                           # 部分安装目标的共享 skills
├── .codex/  .opencode/  .cursor/ ...   # 取决于所装 harness
└── .ecc/
    └── memory/                        # Memory Vault（需单独装 ecc-universal runtime 并 init）
```

- 默认推荐是**全局**（`~/.claude/...`）安装；`/plan`、skills、agents、rules、hooks 很多是用户级共用。
- 项目局部装时会把上述组件放到项目目录中。它更接近“agent 性能优化组件套装”，不是 starlink-harness 那种单点 scaffold。

---

## 11. Agent OS

```text
# 用户基础安装
~/agent-os/
├── commands/agent-os/*.md
├── profiles/<profile>/standards/...
├── scripts/project-install.sh  ...
└── config.yml

# 项目内安装
your-project/
├── agent-os/
│   ├── standards/
│   │   ├── index.yml
│   │   └── api/... database/...      # 你的项目代码标准
│   ├── specs/2026-01-15-1430-user-comments/
│   │   ├── plan.md  shape.md  standards.md  references.md
│   │   └── visuals/
│   └── product/{mission,roadmap,tech-stack}.md
└── .claude/commands/agent-os/*.md     # 其他工具对应目录
```

- v3 仍保存 specs/product/standards，但**已把 task breakdown / implementation orchestration 交给 coding agent 自己**，不再原生生成 `tasks.md`。
- 所以它是“项目上下文 + 标准 + spec 存储脚手架”，不是当前形态的任务 ledger。

---

## 12. LoopForge

- **不往业务仓库写 task 文件脚手架**。它是自托管的独立平台：Docker Compose 起服务（MySQL + platform），在 Web UI 里建项目、接 GitHub。
- 业务代码在它自己的 Docker sandbox 里 checkout，任务、LOOP 节点、需求、artifacts、审批状态在平台数据库 / UI 里。
- 其 `loopforge-cli` 的 Local 版曾在项目里保存 `artifacts/{task_slug}/...`，但官方已标 **deprecated / 计划 sunset**，不要按这个设计新项目。

---

## 读图要点

1. **有统一项目内任务目录且持续更新状态**：starlink-harness、BMAD v7、GSD Core、Spec Kitty、Spec Kit、OpenSpec、Task Master。
2. **只有计划文档 / 记忆，没有持续任务状态**：Superpowers、Compound Engineering、ECC。
3. **插件级、不复制项目脚手架**：Superpowers、Compound Engineering、ECC。
4. **平台数据库而非 repo 文件**：LoopForge。
5. **安装作用域很重要**：GSD、OpenSpec、Spec Kit 等都有 global/local scope 区别；不要把用户目录的文件误认为会进仓库。

---

## 参考来源

- starlink-harness：<https://github.com/HAOFUYANG/starlink-harness>（本地 clone 的 `README.md` 与 `harness.py --dry-run` 清单）
- Spec Kit：<https://github.github.io/spec-kit/cheat-sheet.html>、<https://github.github.io/spec-kit/installation.html>、<https://github.github.io/spec-kit/workflows/overview.html>
- OpenSpec：<https://openspec.dev/docs/setup>、<https://github.com/Fission-AI/OpenSpec>
- BMAD：<https://docs.bmad-method.org/reference/ticket-tree/>、<https://docs.bmad-method.org/reference/configuration/>、<https://github.com/bmad-code-org/BMAD-METHOD>
- GSD Core：<https://docs.opengsd.net/core/quickstart>、<https://docs.opengsd.net/core/concepts/planning-artifacts>、<https://docs.opengsd.net/core/installation>
- Spec Kitty：<https://docs.spec-kitty.ai/>、<https://github.com/open-kitty/spec-kitty>（`docs/api/file-structure.md`）
- Task Master：<https://docs.task-master.dev/capabilities/task-structure>、<https://github.com/eyaltoledano/claude-task-master>（`docs/migration-guide.md`）
- Superpowers：<https://github.com/obra/superpowers>、`skills/writing-plans/SKILL.md`、`skills/brainstorming/SKILL.md`
- Compound Engineering：<https://github.com/EveryInc/compound-engineering-plugin>、`docs/guides/ce-plan.md`、`docs/guides/ce-work.md`
- ECC：<https://github.com/affaan-m/ECC>（README 的 Plan Canvas、Memory Vault 与安装章节）
- Agent OS：<https://buildermethods.com/agent-os/file-structure>、<https://buildermethods.com/agent-os/migration>
- LoopForge：<https://github.com/Tencent/LoopForge>
