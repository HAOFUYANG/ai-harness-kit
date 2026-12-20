# logs/

本目录记录**跨任务事件**；它不是任务状态的事实源。

- `events.jsonl`：append-only，每行一个 JSON 事件。
- 事件只存元数据（事件名、task/subtask/run id、时间、gate 结果摘要）；不写密钥、全文 prompt 或 token。
- 每个 task 的完整 run 证据仍在 `.harness/tasks/<id>/runs/<run-id>/`，**不移动、不复制**。
- v0.6 起 gate-*.log / worker.log / prompt.md / check.json / worker.json 在写入时自动脱敏，
  常见敏感片段改写为 `[REDACTED:KIND]`（原文不会另存到备份）。
- `archive/` 预留给后续轮转（本版不强制）。
- 可用 `logs` 事件来追踪 `task.created`、`check.finished`、`loop.finished`、`task.finished` 等。

## 查看与安全

```bash
python3 .harness/run.py logs summary                 # 最近检查 + 任务概览 + 脱敏审计
python3 .harness/run.py logs show <task-id>          # 最新/指定 run 的文件与检查
python3 .harness/run.py logs audit                   # 找旧日志里疑似敏感值
python3 .harness/run.py logs sanitize                # 给旧日志脱敏（不可撤销，不留明文备份）
```

自动脱敏是**尽力而为的安全网**，不是“绝对安全”的证明；提交/分享前仍应人工扫一眼。
