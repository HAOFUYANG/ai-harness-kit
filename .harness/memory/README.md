# memory/

这里放**跨任务可复用的经验、决策、踩坑**，不是任务状态、也不是项目事实表。

- `index.json`：机器索引（id / type / title / path / status / tags / paths / source_task）。
- `decisions/`：`ADR-0001.md` 等决策记录。
- `lessons/`：`L-0001.md` 等教训记录（正文可编辑）。
- `inbox/`：可选的手写草稿；`memory add` 的 candidate 也在各自 type 目录，状态由 index 标记。

记忆必须带依据（文件/任务 ID/命令/日期），并标状态：candidate / active / stale / superseded。
不把完整聊天日志、密钥、临时截图写进来。

## CLI

```bash
python3 .harness/run.py memory search "登录 密码"          # 默认只搜 active
python3 .harness/run.py memory list --status candidate
python3 .harness/run.py memory add --type lesson --title "..." --body "..."   --tag login --path src/views/login/index.vue --source-task <task-id>
python3 .harness/run.py memory approve L-0001               # candidate -> active
python3 .harness/run.py memory supersede L-0001 L-0002      # 旧条目标记 superseded
python3 .harness/run.py memory stale L-0001                 # 标记过时
```

新记忆默认 `candidate`；`approve` 后才进入 Agent 的默认 recall。`memory search` 是
标准库关键词检索，不是向量搜索；默认只返回 5 条 active 摘要，正文用 `memory show` 查看。

- `analysis/` = 从配置/代码扫描出来的项目事实（可重算）。
- `memory/` = 人工/任务沉淀的长期经验（可引用但要带证据）。
- `tasks/<id>/context.md` = 当前任务的工作记忆。
- `tasks/<id>/progress.json` + `handoffs/` = 结构化进度与只追加的交接历史。
