# 方案 1 的参考分析：哪些开源 Harness 思路值得借

> 配套文档：[PLAN-01-项目感知Harness初始化.md](PLAN-01-项目感知Harness初始化.md)  
> 目的：从之前对比过的开源项目中，筛选出适合 ai-harness-kit「项目感知的 init / analyze」的工程结构、角色、prompt、门禁和记忆设计。  
> 日期：2026-12-18  
> 原则：借“机制”，不借“仪式”；借“约束”，不借“体量”。

---

## 0. 一句话结论

最值得借的四个核心思路：

1. **Agent OS 的 Discover Standards**：规范不是模板写死，而是从当前代码库中“发现”并索引，按需注入。
2. **Spec Kit 的 Constitution + 分阶段产物**：把项目不可违背的原则与 spec/plan/tasks 分开；每个阶段有明确输入输出。
3. **GSD Core 的持久状态 / 新鲜上下文**：`.planning` 这种仓库内状态快照能让新会话快速恢复，不依赖聊天历史。
4. **Task Master / Spec Kitty 的机器可读任务清单 + 依赖与状态**：人读 Markdown、机器读 JSON/YAML，有稳定 ID 和可追踪状态。

其他项目分别在不同维度补充：

- **OpenSpec**：轻量 change 文件夹 + `tasks.md` checkbox 作为唯一进度源；
- **Superpowers**：把“先设计、再计划、TDD、独立 review、完成前验证”做成必须遵守的流程；
- **BMAD v7**：角色、Ticket Tree、分层配置和定制覆盖；
- **Compound Engineering**：把每次经验写回知识库，让下一次更简单；
- **ECC**：hooks/权限/记忆分层的“运行期约束”；
- **Spec Kitty**：work package、lane、worktree 与 review/accept/merge 状态；
- **LoopForge**：Agent / Script / Human gate 的显式流程节点与审批边界。

---

## 1. 先把“能借什么”放在一张表里

| 项目 | 最值得借的机制 | 对应方案 1 的落点 | 不建议照搬 |
|---|---|---|---|
| **GitHub Spec Kit** | Constitution；spec/plan/tasks 分离；`checklists`；`converge` 把遗漏补回 tasks；workflow 有 run id 和可恢复状态 | 在 `project.md` 放“项目硬原则”；`analysis/quality.md` 用 checklist；`analyze --refresh` 有“converge”思想：把新发现的 gap 追加到报告 | 整套多阶段 SDD 流程、几十个模板和扩展体系 |
| **OpenSpec** | 每个 change 一个目录（proposal / design / tasks / delta spec）；**进度只在 tasks.md checkbox**；完成后 archive；`config.yaml` 存项目级 context 与 rules | `.harness/analysis` 保持“薄”；`profile.json` 做唯一事实源；自动分析与人工备注分离；可保留历史分析快照 | 强制走 change/archival 的完整生命周期 |
| **Superpowers** | Brainstorm → 写计划 → TDD → 独立 review → verify-before-completion；计划必须包含准确文件路径、可执行验证步骤；fresh subagent block 级审查 | 给 `CONTRACT.md`/角色 prompt 增加“先读分析证据、先复现、验证再交付”；`ownership.md` 明确目录边界；未来以独立 reviewer 审查 | 每次都非常长的交互式问卷、硬性全流程 TDD gate |
| **BMAD v7** | Ticket Tree（program/initiative/epic/story）；`tickets.toml` 的依赖、covers、verify、hitl、risk；`plan.md` frontmatter 状态；`tickets.py next`；`custom/` 团队/个人覆盖 | `profile.json` 的 schema 借用“可追踪 ID + 状态”；冲突/人工覆盖分层；`ownership` 用 role-scope；`project.md` 是 Chief-of-Staff 入口 | 全套多角色会议、繁重模板、强制层级化的程序/项目/史诗 |
| **GSD Core** | `.planning/` 持久状态；PROJECT/REQUIREMENTS/ROADMAP/STATE/CONTEXT；每 phase 的 PLAN/SUMMARY/VERIFICATION/UAT；discuss→plan→execute→verify→ship；fresh context | 方案 1 的 `project.md` + `analysis/` 是“快照”；每任务仍用 `.harness/tasks/<id>/context.md` 做交接；refresh 输入指纹 + 当前状态 | 大量 phase 文档、每阶段重开子 Agent、完整 UAT 仪式 |
| **Spec Kitty** | repo-native mission 状态；`wps.yaml` 机器可读 WP manifest；IC→WP 追踪；work package lane；worktree 隔离；review/accept/merge gates；charter；retro | 分析结果机器 + 人类双读；ownership 与 acceptance 可引用稳定 ID；未来可扩展 worktree/parallel lane；`analysis/decisions.md` 可存 charter/决策 | 4.0 RC 的整套 mission/lane/worktree 运行时 |
| **Compound Engineering** | plan 内 `U1…` 稳定单元 ID；每 unit 的测试场景；`docs/solutions/` 沉淀经验；review receipt；`/lfg` 有界 CI 修复循环 | gate 候选引用 `profile.json` facts；task 验收引用稳定 ID；后续 `task finish` 可写 `lessons/` 或 `analysis/decisions.md`；保留“学习回写” | 39 个技能全家桶、自动 PR/CI 的完整自治流程 |
| **Task Master** | `.taskmaster/tasks/tasks.json`：id/status/dependencies/priority/subtasks/testStrategy/metadata；依赖感知的 next；PRD→task | `profile.json` 的机器结构；`analysis` 中的 gap 可以有 id/severity/evidence；下一步可提供 `analyze` 推荐动作 | 把所有开发任务都塞进 JSON、所有命令都让 LLM 推断 |
| **Agent OS** | **Discover Standards**（从代码库发现标准）+ 标准索引 + 按需 inject；standards vs skills；profile/inheritance；product/spec 目录 | 方案 1 最核心的借鉴：`project.md` 不是凭空写规则，而是 **scan→deduce→evidence→index**；`conventions.md` 可附 `standards/index`；按角色/任务只注入相关片段 | v3 已把 task breakdown 交给 agent；不要把 standards 当绝对正确 |
| **ECC** | hooks 做确定性约束；Memory Vault 与 transcript 分离；Plan Canvas 人工审阅；skills 渐进加载；fresh-context reviewer；权限/工具范围 | 把“项目事实”与“计划/上下文”分离；`doctor` 可基于 hook 式检查（结构检查）；控制 prompt 加载范围；权限边界写进 ownership | 324k star 的大而全组件库；全局 hooks 的复杂度 |
| **LoopForge** | 把流程拆成 Agent / Script / Human gate / Sub-LOOP；角色可带 rules/skills/gates/artifacts；节点级 artifacts、审批、重试；Docker 沙箱 | `config.json.gates` 与 `analysis/quality.md` 体现“Script gate 不由 LLM 判”；ownership + human gate；未来可做工作流图 | Docker/MySQL 平台；完整团队平台化 |

---

## 2. 工程结构方面的可借鉴点

### 2.1 人读 + 机读双轨

最成熟的组合是：

- `profile.json`（Task Master 的 `tasks.json`、Spec Kitty 的 `wps.yaml`、BMAD 的 `tickets.toml` 思路）
- `analysis/*.md` + `project.md`（GSD、Spec Kit、OpenSpec 的 Markdown 惯例）

**落地到方案 1**：保持原方案的 `profile.json` + `analysis/*.md` + `project.md`。建议新增：

- `profile.json` 每条事实带 `id`（如 `F-001`），文档中用 `[F-001]` 引用；
- 每条 gap 有 `G-001`，任务/验收可引用；“gap”可被 `doctor` 列出为下一步；
- `analysis/conventions.md` 用“标准索引”，再按角色加载，不要求所有角色读完整分析。

### 2.2 报告要能“重生成”，但不能覆盖人工信息

- Spec Kit 用 `.specify/feature.json` 指向当前 feature；
- GSD 用 `.planning/STATE.md` 做当前状态，`continue-here.md` 做跨会话交接；
- BMAD 用分层配置：`_bmad/config.toml` ← `custom/config.toml` ← `custom/config.user.toml`，高层覆盖低层；
- OpenSpec 归档旧 change，保留历史。

**落地**：

- 生成区 marker + `input_digest` 已写在方案 1；
- 再从 BMAD 借一个更清楚的层级：**自动生成 → 团队覆盖 → 个人覆盖**：
  - `analysis/*.md` = `generated`，只读自动刷新；
  - `analysis/notes.md` / `project.md` 人工区 = 项目覆盖；
  - 可选 `analysis/local.md` = 个人本地覆盖（gitignore）。
- 不把分析文件加入 `manifest.json`，保持“受管文件”和“项目数据”分离。
- 可以借 Spec Kit 的 `feature.json` 思路给任务加一个 `.harness/current.json` 指针（后续，不是 init 必需）。

### 2.3 不要生成太多层级的目录

BMAD 的 vault 层级、GSD 的 phase 文件群、Spec Kitty 的 mission/WP 都很强，但容易让“项目画像”变重。

**建议方案 1 保持**：

```text
.harness/
  project.md
  profile.json
  analysis/{overview,architecture,conventions,quality,ownership,risks,glossary}.md
```

最多加一个 `analysis/notes.md` 人工区。不要一开始就引入 phase / epic / mission / WP / LOOP 等完整运行时目录——那是任务执行层，不属于 init 分析层。

### 2.4 机器可读的“索引”

- Agent OS 的 `standards/index.yml` 把标准按主题索引；
- Spec Kitty 的 `wps.yaml` 是 work package manifest；
- Task Master 的 `tasks.json` 是任务状态主库。

**落地**：可以在 `profile.json` 里放 `documents[]` / `topics[]`：

```json
"documents": [
  {"topic": "quality", "path": ".harness/analysis/quality.md", "load_for": ["qa","devops"]},
  {"topic": "conventions", "path": ".harness/analysis/conventions.md", "load_for": ["frontend","reviewer"]}
]
```

这样角色 prompt 就能按需加载，不把整个分析塞进上下文。

---

## 3. 角色（Roles）方面的可借鉴点

### 3.1 角色不是“人设”，而是职责 + 文件范围 + 验收边界

- **Spec Kitty**：work package 有 owner、lane、scope、status、review/accept；
- **BMAD**：每个 agent 有明确角色、菜单、workflow 和阶段产物；
- **LoopForge**：role 带 prompt、executor、model、rules、skills、MCP、artifacts、gates；
- **Superpowers**：实现者与 reviewer 用 fresh context 分离，review 是 gate 不是口号；
- **Agent OS**：标准可按关联注入，不强迫所有人共享同一大上下文。

**建议方案 1 的 `ownership.md` 至少包含**：

```text
role         owns（可写）                  read_only（只读/禁止改）
architect    docs/architecture, .harness/analysis/architecture.md  src/**
frontend     src/views, src/components    src/api (contract only)...
qa           tests / 验收证据脚本           src/**
reviewer     无写权限；只读 + 出评审        全仓只读
```

注意：**Scope 是协作约束，不是权限隔离**。真正权限仍由 opencode 的工具授权/沙箱负责。

### 3.2 角色映射可配置，但不写死前端

当前 kit 的 9 个角色是通用角色。项目应生成“哪些角色存在 / 哪些目录归谁”。例如 `vue3-element-admin` 可默认：

| 角色 | 本项目对应 |
|---|---|
| lead | 研发负责人，读 `profile.json` 和 `analysis/` 入口 |
| frontend | 主要实现角色：`src/views`、`src/components`、`src/composables` 等 |
| qa | 因为当前无测试，先负责“补测试方案 + 验证命令”；不是假称已有测试 |
| reviewer | 独立只读 review，核对 `conventions.md` / `quality.md` |
| architect | 只在跨模块/路由/状态/权限/构建配置变更时启用 |
| backend/devops | 当前前端项目可能低活跃，相关目录为空或限 `mock/`、`.github/`、部署配置 |

**不要做的事**：不要把 9 个角色都强制跑一遍。角色选择应由任务类型和项目画像决定（quick 可能只用 lead/frontend/qa/reviewer）。方案 1 可以在 `profile.json` 里给 `recommended_workflow` 或 `role_activity`。

### 3.3 用角色决定“谁读哪些上下文”

从 Agent OS 的 inject standards / ECC 的渐进加载借：

- `frontend` 读 `conventions.md#frontend` + `architecture.md#modules` + `quality.md#commands`；
- `qa` 读 `quality.md` + `risks.md`；
- `reviewer` 读变更涉及的部分 + `conventions.md`；
- 不要每个角色都读七篇分析。

### 3.4 写入职责边界

- Spec Kitty 的 work package / worktree；
- Superpowers 的 using-git-worktrees、finishing branch；
- GSD 的 plan 执行与 fresh context。

**对方案 1 的启发**：`ownership.md` 之外还可以记录 `parallel_safety`：哪些目录可并行、需要 worktree、禁止同时改的共享文件（锁文件、入口文件、路由表）。这比单纯“角色说明书”更实用。

---

## 4. Prompt / 工作流设计方面的可借鉴点

### 4.1 先“读项目”，再动手

- Superpowers 的 brainstorming → design doc → writing-plans；
- GSD 的 discuss → plan → execute → verify；
- Spec Kit 的 constitution → specify → clarify → plan → tasks → implement → converge；
- OpenSpec 的 propose → design → tasks → apply → archive。

**对 init 生成的 prompt/规则的影响**：

- 在 `CONTRACT.md` 或 `project.md` 顶部加规则：**执行任务前先读本项目的 `project.md` 与 `analysis/` 的相关部分；`profile.json` 是事实，`inferred` 不是命令**。
- `quality.md` 里“候选 gate 未实测”要显式呈现；prompt 要告诉 Agent：
  - 不要谎称命令通过；
  - 如未验证，先跑 `check` 或标记未验证；
  - 如果环境未安装依赖，要说明，不要“假设能跑”。

### 4.2 记录“决定”和“反证”，不只是流水账

- GSD 的 `CONTEXT.md` 有 `<decisions>`，`DISCUSSION-LOG`；
- BMAD 的 plan frontmatter 有 `baseline_revision`、`status`、`blocked_reason`；
- Compound 的 plan 有 Decision、Scope、Risks，且执行后把经验写回 `docs/solutions`；
- Spec Kitty 有 retrospective。

**对方案 1**：

- `analysis/architecture.md` 不要只列目录；加“已确认的架构决策 / 未确认假设 / 证据来源”。
- 可以在方案 1 的 `analysis/risks.md` 中预留 `decisions_open`；
- 后续 `task finish` 可以追加到 `.harness/knowledge/lessons.md`（不是 init 必须，但设计上应预留）；
- 任务验收要引用稳定 ID（如 `A-001`），避免语义漂移。

### 4.3 Prompt 里明确“规范优先级”

- OpenSpec：项目 `config.yaml` 存 context 与 rules；项目 config 优先；
- Spec Kit：constitution 权威；
- GSD：PROJECT.md 的约束是 binding；
- 本 kit 已有：项目规则优先于通用模板。

**建议**：在 `project.md` 固定一段“优先级”：

```
1. 用户本次任务明确要求
2. 项目已有硬规则（README / AGENTS / linter / CI）
3. analysis/*.md 中的 verified 事实
4. analysis/*.md 中的 inferred 说明
5. Harness 通用推荐
```

### 4.4 把“完成标准”写具体

- Superpowers 的计划每一步都带“Run: … Expected: …”和 exact file paths；
- GSD 的 PLAN 有 `<task>` + acceptance criteria；
- Compound plan 每 unit 有 Test Scenarios；
- LoopForge 的 Script gate 是退出码判定，不由 LLM 口述。

**对 init 的影响**：

- `quality.md` 必须写“候选 gate 的 argv、来源、副作用、当前验证状态”；
- `project.md` 的“常用命令”要给可直接复制的 argv，不只描述；
- `conventions.md` 每条规范尽量有反例/检查方式（如“不要用 `pnpm lint` 作为 gate：它带 --fix”）。

### 4.5 用“新鲜上下文 + 独立审查”而非单一长会话

- GSD 的核心就是 fresh-context 子 Agent 对抗 context rot；
- Superpowers 的 subagent-driven-development 是每个任务 fresh implementer + fresh reviewer；
- ECC 也强调 fresh-context reviewer。

**对方案 1**：不涉及 init 的执行，但 `project.md` 的阅读指南应提醒：

- 每个任务从 `brief.md` + `context.md` + 相关 `analysis` 片段恢复；
- reviewer 不复用实现者已满载的上下文；
- 不要把所有历史分析一次性塞给 agent；用 `profile.json` 取事实 + 按需读文档。

### 4.6 “不会忘记”的知识沉淀

- Compound Engineering 的 `docs/solutions/`；
- GSD 的 `.planning/threads`；
- ECC 的 Memory Vault；
- Spec Kitty 的 retrospective。

**建议后续**：在 `.harness/knowledge/`（或 `analysis/notes.md`）积累“本项目真实踩坑”而不是重复生成静态分析。可在 `task finish` 后追加一条 lesson（带任务 ID、日期、证据）。第一期只留接口，不强求自动写。

---

## 5. 质量门禁 / 验证方面的可借鉴点

| 项目 | 关键原则 | 如何借鉴 |
|---|---|---|
| Spec Kit | workflow 有 review gate 和 shell 任务；阶段有 checklist；`converge` 查漏 | `quality.md` 分段：candidate → verified → missing；`analyze --refresh` 报告新缺口 |
| OpenSpec | progress = checkbox；无隐藏状态；archive 前校验 | `profile.json` 是事实源；Markdown 的 checkboxes 不承担项目事实；用机器数据保证确定性 |
| GSD | verifier 结构化 PASS/FAIL、evidence；UAT；plan check | 门禁的每条候选要有“证据/验证方式”；不要把 known fail 写成 pass |
| LoopForge | Script gate 是 exit code，不是 LLM 描述；Human gate 可审核 | `config.json.gates` 使用 argv；`doctor` 提示 candidate 未验证；人工确认的 finish 仍保留 |
| BMAD | ticket verify 字段 + plan status + hitl/risk/done_checkpoint | `profile.json.gaps` 带 severity/evidence；将来 task 可以引用 gap IDs |
| Superpowers | verification-before-completion：宣称完成前必须真的验证 | 规则：Agent 不可从 `package.json` 有脚本就推断通过；必须 `pnpm` 实测 |
| Task Master | `testStrategy` 是任务结构的一部分 | task brief 的验收标准中必须写可执行的验证方式（argv） |

**结论**：在「方案 1」中继续坚持 `init` 只生成 candidate gate，不执行、不声称已验证；但要让 `doctor` 对 `candidate` 与 `verified` 有独立状态，避免用户误以为“有 gate 配置 = 验证过了”。

---

## 6. 状态 / 记忆 / 刷新方面的可借鉴点

- **GSD**：`STATE.md`（当前位置、决策、阻塞、last known good）、`continue-here.md`（跨会话 handoff）、phase CONTEXT。
- **BMAD**：`_bmad/custom` 分层覆盖，`config.toml` 的团队/个人优先级；
- **Spec Kitty**：mission/WP 状态、retrospective；
- **Compound**：`docs/solutions` 让知识复利；
- **ECC**：memory vault 与 transcript 分离，可做跨 harness handoff；
- **OpenSpec**：change 的 archive 与 delta spec。

**建议把方案 1 的记忆分层**：

1. **项目事实层**：`profile.json` + `analysis/*`（分析自动生成，带 input_digest、来源、置信度）。
2. **人工知识层**：`project.md` 人工区、`analysis/notes.md`、未来 `knowledge/lessons.md`。
3. **任务状态层**：沿用现有 `.harness/tasks/<id>/{brief,plan,context,task.json,delivery}.md`。
4. **运行证据层**：`runs/<id>/...` 与 `check.json`。

不要把“项目事实”“个人备注”“任务状态”“操作日志”混在一个文件里。

---

## 7. 安装 / 升级 / 适配方面

- **BMAD**：只有覆盖层的优先级（base → team → personal）；不要覆盖用户自定义。
- **OpenSpec**：`--scope project/global` 显式，避免“以为写进仓库其实只装到用户目录”。→ 我们的 init 分析永远写项目 `.harness`（不是全局）。
- **Spec Kit**：`init --here --force` 在已有仓库有冲突处理；`--dry-run` 先看。
- **ai-harness-kit 现有**：manifest 哈希、backup/restore、managed block 合并。方案 1 应保持这些；分析文件不加入 manifest。

**建议的 manifest / upgrade 规则**：

- 受管 kit 文件：仍旧记录哈希并保护；
- 自动分析文件：单独记录 `input_digest`，不参与 drift；
- 人工项目数据：不覆盖；
- `upgrade` 后提示 `analyze --refresh`，不自动猜 change；
- 提供 `--dry-run` 先查看将生成的 analysis 文件。

---

## 8. 该克制、不宜照搬的部分

1. **BMAD 的全量角色/流程体系**：会引入高 ceremony，和“轻量脚手架”冲突。借 Ticket Tree 的状态/依赖设计即可。
2. **GSD 的全套 phase 文件和每阶段 subagent**：对长项目有效，但作为 init 默认太重；先借“项目状态快照 + 按需上下文”，其余逐步开放。
3. **Spec Kitty 的 worktree/lane 多 agent 调度**：需要实际多 agent 运行、隔离和合并流程，先不纳入 init。
4. **LoopForge 的 Docker/MySQL/Human-gate 平台**：它解决的是团队级编排，不是仓库分析；只借“Script gate 退出码 + human gate 不是口头判”的思想。
5. **ECC 的大而全 hooks 和 memory vault**：其组件众多、全局耦合强；只借“事实/记忆/计划分层”和“hook 做确定性检查”的概念。
6. **Superpowers 的强制提问/TDD 门槛**：对空仓库/调研/文档任务不适用；在任务工作流里按任务类型决定是否启用。
7. **Agent OS 的自动发现规范**：是**推断**，不能当 validated；必须保留 evidence/confidence，不能用模型猜测代替配置。
8. **Task Master 的“自动按 PRD 生成任务”**：可作为后续可选能力，不应在 init 阶段自动生成任务。当前方案 1 只生成分析 + 候选 gate，不创建任务。

---

## 9. 对方案 1 的建议修订（按优先级）

### P0 — 直接改进方案 1

1. **在 `project.md` 加“项目硬原则/优先级”小段**（Spec Kit constitution + Superpowers priority）。
2. **在 `profile.json` 给 facts/gaps 稳定 ID**（BMAD / Task Master / Spec Kitty / Compound 的 ID 思路）。
3. **`profile.json.documents` 加 topics/load_for 索引**（Agent OS standards index），供角色按需加载。
4. **`analysis/conventions.md` 记录“发现规则”而不是凭空规范**（Agent OS Discover Standards），每条有 source/confidence。
5. **`quality.md` 的 gate 状态改为 candidate / verified / missing**，`doctor` 也报告（LoopForge / GSD / Superpowers）。
6. **`profile.json` 加 `input_digest`、`sources`、`documents`、`gaps` 与 `generated_at`**，已知。

### P1 — 后续扩展

7. **人工区/团队覆盖/个人覆盖分层**：`project.md`、`analysis/notes.md`、可选 local ignore（BMAD layered config）。
8. **`analysis/decisions.md` / `analysis/lessons.md`** 在任务后追加经验（Compound / Spec Kitty retro / GSD）。
9. **`ownership.md` 同时记录 parallel/write safety**（Spec Kitty lane/worktree + Superpowers worktree）。
10. **`doctor` 给出“next action”建议**（BMAD `bmad-help` / Task Master next; e.g. “先补 Vitest，再补 test gate”）。
11. **任务验收引用 stable IDs**（gap ID / acceptance ID）并写 `verification`。
12. **`task finish` 后写一条 learned note**（Compound）、带任务 ID/日期/证据。

### P2 — 不放进 init

- 全量工作流图、Docker sandbox、LOOP runner、worktree lane 自动调度；
- 强制始终 TDD、brainstorm 后人工审批；
- 自动创建任务、自动跨仓库同步；
- 模型调用作为 init 的必需步骤。

---

## 10. 最后一句

这 10 多个项目里，最贴合“方案 1”的不是某一个产品，而是 3 个设计习惯的组合：

- **Agent OS 的“从仓库发现规范 + 标准索引 + 按需注入”**
- **Spec Kit / GSD 的“原则/状态/证据文件化，且可恢复”**
- **Task Master / Spec Kitty / Compound 的“机器可读 ID + 可追踪状态 + 学习回写”**

其余项目主要用于检查我们的方案**别遗漏门禁、角色边界、review 和预算**——而不是把它们的全部流程搬进来。
