<!-- ai-harness:begin -->
## starlink-harness 1.0.1

开始工程任务时读取 `.harness/CONTRACT.md`，按当前 workflow 的 `context_policy` 用 `python3 .harness/run.py task context <id> --role <role>` 获取上下文入口；不要默认加载全部分析或历史日志。
任务入口：`python3 .harness/run.py --help`；版本检查：`python3 .harness/run.py status`。
按需读取 `.harness/workflows/index.json` 与 `.harness/roles/index.json`（摘要及 prompt 路径）；遵循项目原有具体规则。
<!-- ai-harness:end -->
