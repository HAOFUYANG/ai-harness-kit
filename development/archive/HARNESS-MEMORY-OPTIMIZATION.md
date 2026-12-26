# 基于“未完成任务 + 代码提交 + 换人续接”场景：Harness 记忆能力还缺什么

> **v0.7.0 注：内置 skill 与内置 MCP 已移除；本文相关段落仅作历史记录。**


日期：2026-12-19
对应实现：starlink-harness v0.4.0 本地预览版 / vue3-element-admin-master demo

> **2026-12-19 更新：** v0.5.0 已实现本文 P0 的大部分：`memory add/list/search/show/approve/
> supersede/stale`、`task claim/checkpoint/handoff/progress`（`progress.json` + `handoffs/`）、
> owner/branch/commit 字段、`harness-memory` skill、MCP 只读 memory/progress 工具与 doctor 统计。
> 仍待后续：跨机器 lock/claim 冲突、自动候选记忆、语义检索、repo-wiki 引用。
> 使用说明见 `starlink-harness/development/releases/v0.5-memory.md`。

## 结论

**有，而且需要优先优化。** 当前 v0.4 已经有“任务可共享”的最低基础，但它更接近
**任务文件 + 人工 context.md**，还不是一个可靠的“项目记忆系统”。

它现在能解决：
- 任务目标、验收、状态、子任务结果都在仓库：`.harness/tasks/<id>/`；
- `task list / show / next` 可以读；
- `check` 有 `last_check` 和 runs 证据；
- `profile.json / analysis/` 提供项目事实。

但以下能力还不够：
1. **没有结构化的任务 checkpoint / handoff 记忆**（只有自由文本 `context.md`）；
2. **没有记录 owner / branch / commit / “谁在什么时候做到哪”**；
3. **memory 目录只是空骨架**，没有 add / recall / approve / stale 的实际工作流；
4. **memory 没有接入角色 prompt**，Agent 不一定会读；
5. **没有自动把 check 失败、未决问题、下一步写入可续接状态**；
6. **没有跨开发者的冲突/认领/合并策略**；
7. 没有分析/记忆的“新鲜度”联动（analysis 有 `input_digest`，memory 没有）。

---

## 1. 对“换人续接”最重要的缺口：任务 handoff 记忆

当前 `context.md` 是自由文本，完全靠上一个 Agent/开发者主动写。真实交接中常见：

- A 写了代码但没跑 check，status 可能还是 `ready`；
- A 更新了 `context.md`，但 B 看不出“已验证/未验证/失败过什么”；
- A 的本地尝试、失败路径、决策原因只在聊天里，未提交；
- B 修改了 `context.md`，旧 `last_check` 因 fingerprint 变化而失效；
- 没有 owner，两个人都以为对方在做；Git 冲突靠人工。

### 建议：新增“任务 checkpoint / handoff 记录”（P0）

在不破坏现有结构的前提下，给 `.harness/tasks/<id>/` 追加：

```text
.harness/tasks/<id>/
├── task.json
├── brief.md  plan.md  context.md
├── progress.json                 # 新：结构化当前进度（可覆盖）
└── handoffs/                     # 新：只追加，不覆盖
    ├── H-0001-alice.md
    └── H-0002-alice.md
```

`progress.json` 建议字段：

```json
{
  "schema_version": 1,
  "task_id": "login-autofill",
  "updated_by": "alice",
  "updated_at": "2026-12-19T16:00:00Z",
  "status": "in_progress",
  "branch": "feat/login-autofill",
  "head_commit": "abc123...",
  "done": ["已给用户名输入框加 autocomplete"],
  "verified": [
    {"claim": "typecheck", "evidence": "runs/r-.../check.json", "passed": true}
  ],
  "not_done": ["密码输入框的属性还没加"],
  "blockers": ["等待确认是否要支持 current-password"],
  "next_steps": ["修改密码输入框", "运行 check"],
  "decisions": ["只改 login/index.vue，不改登录 API"]
}
```

`handoffs/H-0001-alice.md` 是“追加的交接记录”，包含：

- 时间、from、branch、head commit；
- 当前完成 / 未完成 / 已验证 / 未验证 / 阻塞 / 下一步；
- 试过但失败的方案（**失败记忆**）；
- 下一步推荐要读哪些文件/运行什么命令。

**为什么不是只改 context.md：**
- `context.md` 可读、可改，但会被覆盖，难追溯；
- `handoffs/` append-only，Git 合并更友好，能保留历次交接；
- 机器字段 `progress.json` 供 `task show / task next / doctor / prompt` 读取；
- `context.md` 仍保留为“当前续接说明”，不是废弃。

建议新增（或后续实现）：

```bash
python3 .harness/run.py task checkpoint <id> \
  --by alice --summary "..." --next "..." --blocker "..." --branch feat/x
python3 .harness/run.py task handoff <id> --to bob
```

`task checkpoint` 不应把任务标成 `checks_passed`/`done`；它只是记录进度。
`task handoff` 会把 `owner`/`assignee` 写在 task.json 并追加 event。

---

## 2. 需要 task.json 增补的“共享记忆字段”

新增字段（都是可选，旧数据兼容）：

```json
{
  "owner": "bob",
  "assigned_by": "alice",
  "claimed_at": "2026-…",
  "branch": "feat/login-autofill",
  "base_commit": "…",
  "last_commit": "…",
  "last_progress_at": "2026-…",
  "next_steps": ["…", "…"],
  "blocked_reason": "…"
}
```

- `owner` 只是协作约定，不是锁；真正的并发仍需 Git/PR/任务系统。
- `branch` / commit 用来回答：“B 现在拿到的代码，是不是 A 当时验证的那个版本？”
- `task.json` 的 `last_check` 有 fingerprint；B 拉下代码后先 `check`，确认仍有效。
- `context.md` / `plan.md` 参与 fingerprint；B 更新它们之后旧 `last_check` 会失效，必须重新 `check`。

---

## 3. memory 目录：当前只有骨架，需要真正“可用”

v0.4 只生成了：

```text
.harness/memory/
├── index.json      # 空 entries
├── decisions/
├── lessons/
├── inbox/
└── README.md
```

还没有：
- `memory add/list/search/approve/supersede` 的 CLI；
- 召回/注入到角色 prompt；
- 从 task/check/finish 生成候选；
- 过期、替代、证据关联；
- 按 path / tag / task 的匹配检索。

### 建议的 P0/P1 能力

**P0（先让记忆可用）**

```bash
python3 .harness/run.py memory add --type lesson \
  --title "密码输入不能用 v-model.trim" \
  --tags login,password \
  --paths src/views/login/index.vue \
  --source-task <id> \
  --body-file note.md

python3 .harness/run.py memory search "login password"
python3 .harness/run.py memory list
```

- 新记录先进入 `memory/inbox/` + `status: candidate`；
- 人工/主 Agent 以 `memory approve <id>` 后变 `active`；
- 修改旧记忆用 `supersede`，不物理删除；
- `memory/index.json` 是机器索引，正文是 Markdown；
- 检索按 tags / path / task / fulltext；
- Agent 开始任务时，按 task 的 tags/paths 找 top-N 记忆并注入。

**P1（让记忆跟着代码变化）**

- 每条 memory 记录 `source_refs`、`last_verified`、`input_digest`；
- `doctor` 报告 stale memory / 未审候选；
- `task finish` 后可生成候选 lesson（需人工 approve）；
- 关联 `analysis` / `wiki` / code path；
- 记忆只做上下文，不当成结论；引用必须带 id/source。

**要区分的四层记忆：**

| 层 | 内容 | 特性 |
|---|---|---|
| `analysis/` / `profile.json` | 仓库事实、规范、命令、gap | 自动生成，可刷新，带 `input_digest` |
| `memory/` | 团队决策、教训、踩坑 | 人工/任务沉淀，需 evidence，有 stale/superseded |
| `tasks/<id>/context.md` + `progress.json` + `handoffs/` | 当前任务做到哪 | 可续接，最需要结构化 |
| `wiki/`（后续） | repo-wiki 生成的代码叙事知识 | 可重建，不是事实源 |

---

## 4. 日志 / 证据与记忆的联动

现有 `logs/events.jsonl` 是 append-only 事件，`task.json.last_check` + `tasks/<id>/runs/` 是检查证据。
建议接上：

- 每次 `task checkpoint` → append event `task.checkpoint`；
- 每次 `check.finished` → 已有事件；在 progress 里保留 `passed`、失败 gate 名、run_id；
- `task handoff` → append event + handoff 文件；
- `task finish` → 生成候选 lesson 到 `memory/inbox/`；
- `doctor` 检查：task 是否很久没 `last_progress_at`、analysis stale、memory stale、没有 owner。

但不是把日志复制成记忆：日志保存“发生了什么”，记忆保存“下次应该怎么判断/做什么”。

---

## 5. 对 repo-wiki / 其他知识点的影响

repo-wiki 是“代码结构和知识”的派生层，不是任务 handoff 的替代品。
建议后续：

- `wiki/` 的 page 带 `source_paths` / `input_digest` / `stale`；
- memory entry 可引用 wiki 页面或代码路径；
- 角色 prompt 通过 `context_topics` + task tags/paths 读取相关 wiki/memory 片段；
- 工具入口：`validate` / `refresh` / `search`；
- 禁止 wiki 的推断冒充 verified 配置事实。

---

## 6. 建议的优先级

| 优先级 | 需要优化/实现 | 解决的问题 |
|---|---|---|
| P0 | `progress.json` + `handoffs/` + checkpoint 命令 | 换人能看到结构化进度和“下一步” |
| P0 | `owner / branch / last_commit` 等字段 + 手动手册 | 知道谁负责、用的哪份代码 |
| P0 | memory CLI（add/search/approve）+ stale 标注 | memory 不再只是空目录 |
| P0 | 角色 prompt 按需注入 memory 摘要 | 记忆真正影响接下来的 Agent |
| P1 | check 失败原因/已验证状态写进 progress | 避免重复踩坑 / 重复验证 |
| P1 | task finish 生成候选 lesson | 经验沉淀可复用 |
| P1 | `doctor` 检查 handoff 间隔、stale memory | 团队协作健康度 |
| P2 | repo-wiki 接入、语义检索、跨仓库分享 | 长周期知识库 |

## 7. 最直接的执行结论

**当前 v0.4 解决的是“文件在 Git 里、能读”，还没解决“可靠的记忆传递”。**

如果要按“另一个人拿到代码就能续做”这个目标上线，至少应先补：

1. `progress.json` / `handoffs/` 的结构化 checkpoint；
2. owner / branch / last_commit / last_progress_at；
3. `memory` 的 add/search/approve 与 stale；
4. 把 memory / progress 按需注入到角色 prompt；
5. `doctor` 对 stale / 未审 memory / 任务长期无进展的提示。

这几项补齐后，才从“可手工续接”升级为“团队级可靠续接”。
