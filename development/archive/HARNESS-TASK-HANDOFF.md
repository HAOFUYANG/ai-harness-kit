# Harness 跨开发者任务交接（当前 v0.4 设计）

场景：开发者 A 只完成了一部分任务，把代码提交到仓库；开发者 B 拿到项目后要知道任务做到哪、还要做什么并继续。

> **2026-12-19 更新：** v0.5.0 已新增 `task claim / checkpoint / handoff / progress`、
> owner / branch / commit 字段，以及结构化 `progress.json` + 只追加 `handoffs/H-*.md`。
> 下文“尚无”的字段中 owner/分支/commit 已通过 v0.5 的 checkpoint 记录，但跨机器锁/自动 claim 仍无。
> 当前用法见 `starlink-harness/development/releases/v0.5-memory.md`。

**当前设计的基础答案：任务状态不是存在聊天或某个模型上下文里，而是存在仓库的 `.harness/tasks/<id>/` 里。**
只要把任务目录和代码一起提交，B 就能读出来并续接。

---

## 1. 当前已具备的机制

| 内容 | 文件 | 作用 |
|---|---|---|
| 任务状态 | `.harness/tasks/<id>/task.json` | `status`、acceptance、subtasks、runs、last_check、depends_on、priority、workflow |
| 任务目标 | `brief.md` | 目标/验收/范围/约束，是原题级信息 |
| 执行计划 | `plan.md` | 步骤、文件所有权、依赖、验证方式 |
| **续接上下文** | `context.md` | 发现、决策、证据、阻塞、下一步 — **交接的核心载体** |
| 子任务 | `subtasks/<sid>/{handoff.md,result.md,review.md}` | 分派、结果、独立审查 |
| 检查证据 | `tasks/<id>/runs/<run-id>/...`、`task.json.last_check` | gate 的真实结果与指纹 |
| 任务索引 | `tasks/index.json` | 由 task.json 派生的总览（**不要当事实源**） |
| 事件 | `logs/events.jsonl` | 跨任务 append-only 历史 |
| 项目事实 | `profile.json`、`analysis/*.md`、`project.md` | 接手的项目环境和规范 |

`task list` / `task show` / `task next` / `doctor` 都从这些文件读。

---

## 2. 开发者 A 中途提交时应做什么

1. **更新 `context.md`**，至少写：
   - 当前做到哪一步、哪些已验证、哪些未验证；
   - 已做的决策及依据；
   - 阻塞/未决问题、下一步建议；
   - **未完成提醒**（不要让人误以为已交付）。
2. 更新 `plan.md` 剩余项（用 checkbox 或明确字符串都可以）。
3. 如果已经跑过 `check`：保留 `last_check` / 对应 `runs/<id>/check.json`；如果检查失败，别删证据。
4. 保证 task.json 反映真实状态：`ready / in_progress / blocked / checks_passed / done`
   —— > 注意：当前没有独立的 `task start` / `task pause` 命令。`task new` 建出是 `ready`；
   `delegate`/`accept`/`check` 会置 `in_progress`。如果只是中途停下，`status` 可能仍是 `ready`。
   **不要把 status 当作唯一进度；`context.md` + `last_check` 才是接手续接依据。**
5. 把任务目录和源码一起提交（建议同一个 commit 或同一个 PR 分支）：

```bash
git add src/ .harness/tasks/<task-id>/ .harness/logs/events.jsonl
git commit -m "wip(<task-id>): … 未完成；见 .harness/tasks/<task-id>/context.md"
git push
```

建议不要提交：`.harness/backups/`、`.harness/.lock/`、`node_modules/`、`.env`、密钥。
`tasks/<id>/runs/` 里可能有很长的日志/截图，团队要按敏感信息策略决定是部分提交（至少 `check.json`）还是不入库。
`tasks/index.json` 是派生索引，可以提交；发生冲突时可重建，不要和 `task.json` 手动双重维护。

---

## 3. 开发者 B 接手后的最短路径

```bash
cd <repo>
git pull

python3 .harness/run.py status
python3 .harness/run.py doctor          # 看 gate / analysis stale / gaps
python3 .harness/run.py task list
python3 .harness/run.py task show <task-id>
python3 .harness/run.py task next
```

然后读：

```text
.harness/project.md
.harness/profile.json
.harness/analysis/{overview,quality,risks,...}.md   # 按需
.harness/tasks/<task-id>/brief.md
.harness/tasks/<task-id>/plan.md
.harness/tasks/<task-id>/context.md      # 最重要
.harness/tasks/<task-id>/task.json
.harness/tasks/<task-id>/subtasks/...    # 若有
```

确认当前代码的验证状态：

```bash
python3 .harness/run.py check <task-id>   # 会按当前代码重跑 gates 并刷新 last_check
```

如果 `doctor` 的 `analysis.stale=true`，先：

```bash
python3 .harness/run.py analyze --refresh
```

在 OpenCode 里可以直接说：

```text
继续任务 <task-id>。先读 .harness/tasks/<task-id>/ 下的 brief.md、plan.md、context.md、task.json，再从 context.md 的下一步继续；不要重新建任务。
```

然后让 Harness workflow 继续；完成后由人工验收再 `task finish`。

---

## 4. 现在还不能自动解决的问题 / 限制

1. **context.md 是靠人/Agent 写的，不是自动 checkpoint。** 如果 A 只提交代码不更新 context，B 只能从 diff、task.json 和 runs 推断，效率会下降。
2. **没有 owner / assignee / claim / lease 字段**，也没有跨机器锁。两个人不能实时看到“谁正在改”；需要靠 Git 分支、PR、IM 协调。
3. **没有自动记录 task ↔ branch/commit SHA 的字段**（可在 context.md 里写，非结构化）。
4. **状态粒度较粗**：没有 `step`、`last_worker`、`blocked_reason` 等（`blocked_reason` 目前没由 CLI 写入）。`updated_at` 只由保存操作更新。
5. **Git 合并会冲突**：`task.json`、`context.md`、`events.jsonl` 可能冲突；`tasks/index.json` 是派生数据，不要当事实源。没有自动合并工具。
6. **源码指纹**（`evidence_fingerprint`）包含 `plan.md`、`context.md`、子任务结果等；B 改了 `context.md` 后，原先的 `last_check` 会失效，**必须重新 `check`** 才能基于新证据 `finish`。
7. **没有真正测试设施** 的 demo 里，`check` 只能证明 typecheck/lint/format/style/build，不证明功能行为正确；B 要自己补人工验收或先加测试。

---

## 5. 若要把交接做得更强（后续 v0.5 方向）

- 新增 `task claim / task handoff / task resume`：写 owner、开始/交接时间、当前步骤、handoff 对象；
- task.json 记录 `branch` / `base_commit` / `last_commit` / `claimed_by`；
- 标准 `context.md` 头部固定：`Current step / Done / Verified / Next / Blockers`；
- `doctor` 检测“任务多久未更新、是否 stale、是否有人 claim”；
- `task next` 输出 blocked 原因；可考虑把 task.json 变成 append-only event + projection，减少 merge 冲突。

这些现在还没有实现；当前版本是：
**“用 Git 带着 `.harness/tasks/<id>/` 文件走，靠 `context.md` 和 `last_check` 交接”**。
