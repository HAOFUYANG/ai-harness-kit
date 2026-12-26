# Harness 任务执行日志设计（v0.6.0）

> **v0.7.0 注：内置 MCP 已按要求移除；下文中 MCP 相关条目仅作历史记录。日志脱敏、logs CLI 保留。**


目标不是记录聊天全文，而是回答两个问题：

1. **某次检查/运行到底执行了什么、结果如何、证据在哪里？** → 任务本地 runs。
2. **这个任务/项目从开始到现在发生过什么？** → 全局 events 账本。

另外，`context.md` / `progress.json` / `handoffs/` 是“续接记忆”，不是日志；
`memory/` 是跨任务知识，也不是日志。

> **v0.6.0 更新：** gate 日志 / `worker.log` / `prompt.md` / `check.json` / `worker.json`
> 已在写入时自动脱敏；新增 `logs summary / show / audit / sanitize` 只读/安全命令；
> doctor 增加 logs 审计；详见 `starlink-harness/development/releases/v0.6-logs.md`。

## 1. 任务本地证据：`tasks/<id>/runs/<run-id>/`

`check` 每次生成一个 12 位 hex run id。简单 check：

```text
.harness/tasks/<id>/runs/<run-id>/
├── check.json        # 一次检查的汇总（机器可读）
├── gate-0.log        # 第 1 个 gate 的 stdout+stderr
├── gate-1.log
└── ...
```

`check.json` 结构：

```json
{
  "id": "879c9e4a49df",
  "at": "2026-12-19T09:05:17Z",
  "passed": true,
  "source_unchanged": true,
  "fingerprint": "…",
  "gates": [
    {
      "name": "typecheck",
      "argv": ["pnpm", "run", "type-check"],
      "exit_code": 0,
      "timed_out": false,
      "log": ".harness/tasks/<id>/runs/<run-id>/gate-0.log",
      "seconds": 8.9
    }
  ]
}
```

- 每个 gate 用真实子进程运行，`stdout+stderr` 重定向到 `gate-N.log`。
- 有超时处理；POSIX 下整组进程会被杀。
- `check` 在运行前后各算一次 `evidence_fingerprint`，若 gate 修改了源码/配置/验收/交接结果，
  `source_unchanged=false`，本次判失败。
- `task.json` 中 `runs` 数组保存所有 run id，`last_check` 保存最近一次 `check.json` 内容和 fingerprint。
- `finish` 会校验 `last_check` 的 fingerprint 是否等于当前状态；任何 authored artifact 变化后需重新 check。
- 历史 run 不移动、不覆盖；`logs/events.jsonl` 不复制这些日志内容。

### Loop 的日志

`loop` 每轮会新建一个 run id（同一轮里 worker 和 gates 共用）：

```text
runs/<run-id>/
├── prompt.md          # 本轮发给 worker 的提示词（含反馈摘要与 gate 日志尾部）
├── worker.log         # worker 的 stdout+stderr
├── worker.json        # argv / exit_code / timed_out / seconds / log
├── check.json         # 本轮 gates 报告
└── gate-*.log
```

所以 `runs/<run-id>/` 是一次“worker 轮次 + 检查”的完整可复现证据单元。
`loop.finished` 的 `reason` 可为 `checks_passed / worker_failed / worker_timeout / max_rounds / stagnation`。

## 2. 全局事件账本：`.harness/logs/events.jsonl`

每行一个 JSON 对象，append-only；是最轻量的跨任务时间线。真实示例：

```json
{"at":"2026-12-19T09:05:17.293544+00:00","event":"check.finished","gates":5,"passed":true,"run_id":"879c9e4a49df","task_id":"complex-34e64099b0"}
```

当前写入的事件：

| 事件 | 关键字段 |
|---|---|
| `task.created` | task_id, kind, title |
| `subtask.created` / `.collected` / `.reviewed` | task_id, subtask_id, role |
| `task.claimed` | task_id, owner |
| `task.checkpoint` / `.handoff` | task_id, by, handoff, handoff_to |
| `task.acceptance_changed` | task_id |
| `check.finished` | task_id, run_id, passed, gates |
| `loop.started` / `.finished` | task_id, rounds, timeout, reason |
| `task.finished` | task_id |
| `memory.added` / `.approved` / `.superseded` / `.stale` | memory_id, type/status |

`fields` 用 JSON 的 `sort_keys=True` 写入，时间用 ISO（UTC）。设计上它：

- 只存**元数据**（id、结果摘要、时间），不存全文 prompt、gate 日志、密钥或 token；
- 仅作审计/时间线，**不是任务状态真相源**（`task.json` 才是）；
- 写失败不会让主操作失败（`append_event` 吞掉 IO 异常）；
- v0.9 起 `logs archive` 支持 run 日志归档、events gzip 轮转与 archive 索引；默认阈值见
  `starlink-harness/development/releases/v0.9-log-rotation.md`；
- 已有 `logs summary / show / audit / sanitize / archive`；还没有 tail/follow 命令。

## 3. 和任务状态、交接、记忆的关系

| 数据 | 回答的问题 | 位置 |
|---|---|---|
| `task.json` | 当前状态、验收、last_check、subtasks | `.harness/tasks/<id>/task.json` |
| `runs/` | 某次检查/loop 的真实命令和输出 | `.harness/tasks/<id>/runs/<run-id>/` |
| `context.md` / `progress.json` / `handoffs/` | 做到哪、下一步、谁交接给谁 | task 目录内 |
| `events.jsonl` | 跨任务的事件时间线 | `.harness/logs/events.jsonl` |
| `memory/` | 可复用的决策/教训 | `.harness/memory/` |
| `analysis/` | 可重算的项目事实 | `.harness/profile.json`、`.harness/analysis/` |

## 4. 当前能力的边界/可继续优化

- 已有 `logs summary/show/audit/sanitize/archive`；还没有 tail/follow、分页、run 对比、失败原因聚合；
- v0.9 起有 retention/archive（tar.gz + archived.json 桩）；`logs prune` 真删除归档尚未实现；
- 没有统一的 log level；只有“检查级/轮次级”的结构化记录；
- v0.6 起写入时自动脱敏，但规则是正则启发式：可能漏掉不常见格式/自定义格式，也可能误脱敏；
  `logs audit` 可复查旧日志，`logs sanitize` 可清洗；共享/提交前仍建议人工看一眼，不能当成绝对保证；
- 事件账本不是事务性的；多个开发者并发写 `events.jsonl` 可能有 Git 合并冲突；`append_event` 失败会静默跳过；
- `check` 当前只记录结束事件，没有 `check.started`（开始时间只能看 `check.json.at` 推回 + gate seconds）；
- 内置 MCP 已在 v0.7 移除；没有 MCP 日志读取工具；
- 没有把 worker 的每一步工具调用/LLM token 记录成日志（也不应该默认记录）；`loop` 才记录本轮 prompt 与 worker 输出；
- `run` 日志与 Git commit 没有自动绑定；需在 progress/commit message 中引用。

### 如果要补强（建议优先级）

1. `logs tail --task <id> --run <run-id> [--follow]` 只读命令；
2. `check.started` 事件 + `run.started`（含 argv、cwd、branch/commit）；
3. 已实现：日志轮转与压缩（v0.9 `logs archive`）；
4. 是否提交 runs 的团队策略，以及可选的更细粒度 redaction 规则配置；
5. MCP 只读 `harness_task_runs_list` / `harness_task_run_get`；
6. 与 progress 自动生成"验证摘要"（把 failed gate 首行摘要写入 checkpoint）。
