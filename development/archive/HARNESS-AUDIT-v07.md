# Harness 0.7.0 运行机制审计

> **v0.8.0 更新：** 第 4 项已实现自动任务进度分析（`progress.auto.json` + `task progress`）；
> 第 8 项日志轮转已在 v0.9.0 实现（`starlink-harness/development/releases/v0.9-log-rotation.md`）。


审计对象：`starlink-harness`（v0.7.0）与已升级的 `vue3-element-admin-master` demo。
本次审计不只读文档，也跑了单元测试、CLI、demo 的 `doctor`/`logs` 和 upgrade 幂等检查。

## 结论

主链路可用，发现并修复了 **1 个真实的机制遗漏**（`project.md` 摘要不随 analyze 刷新），
还发现若干**有意识保留的设计边界**（见第 3 节），不是隐藏错误。

## 1. 逐段核查结果

| 环节 | 实际实现 | 结论 |
|---|---|---|
| 安装/升级 | `init/upgrade`、冲突检查、备份、托管 block、runtime 拷贝、dry-run、幂等 | 通过；v0.3→v0.7 的旧数据兼容测试通过 |
| 去除内置 skill/MCP | 不安装 skill/opencode 配置，升级删除旧内置文件；保留 tasks commands/agents、Codex 任务入口 | 通过；demo 已确认清干净 |
| 项目分析 | `analyze` 生成 `profile.json`、`analysis/*.md`；输入 digest；gates/gaps/risks/unknowns | 通过；digest 与最新 profile 一致 |
| 项目摘要 | `project.md` 自动区 + 人工补充区 | **本次修复**：原先 refresh 不会更新摘要，见第 2 节 |
| 任务状态 | `task.json` 是唯一状态源；`tasks/index.json` 派生；`tasks/<id>/runs/` 不动 | 通过 |
| 任务依赖/推荐 | `depends_on`、`priority`、`tags`、`task next`、blocked | 通过（简单排序，非调度器） |
| 角色/工作流 | `roles/index.json`、`workflows/index.json`、`roles/*.md`、`workflows/*.md` | 通过；移除内置 skill 不影响角色与 workflow |
| 门禁/检查 | gate 逐个跑真实子进程、超时、前后 fingerprint、`check.json`、run log | 通过 |
| Loop | worker → check → 反馈 → 下一轮；stagnation / timeout / max_rounds | 通过 |
| 日志 | run 证据 + `events.jsonl` + `logs summary/show/audit/sanitize` | 通过 |
| 日志脱敏 | gate/worker/prompt/check.json/worker.json 写入自动脱敏；旧日志升级 sanitize | 通过；64 测试覆盖 |
| 记忆 | `memory add/list/search/show/approve/supersede/stale`；candidate→active | 通过 |
| 交接 | `task claim/checkpoint/handoff/progress`；progress.json + handoffs/ | 通过；checkpoint 不破坏旧证据 |
| 恢复 | restore 按 before/after hash 防止覆盖后续修改 | 既有测试通过；删除文件用 `after_hash: null` 可恢复 |
| 文档/版本 | 版本三处一致；历史文档已标 v0.7 移除内置 skill/MCP | 基本一致；见第 3 节 |

## 2. 本次审计发现并修复的真实遗漏

### `project.md` 数据过期

- 现象：`analyze --refresh` / upgrade 后会更新 `profile.json` 与 `analysis/*`，但
  `.harness/project.md` 顶部的 `input_digest` 仍是旧值，页面中的 gating/gap 也可能过期。
- 原因：旧逻辑只在 `project.md` 缺失或仍是 0.3.x 占位模板时生成它；用户改过一次后永远不刷新。
- 修复：
  - `analysis.merge_project_md()`：识别自动生成的 `project.md`，刷新自动区，保留
    `## 人工补充区（自动分析不覆盖）` 后面的全部人工内容。
  - 不识别结构的自定义 `project.md` 仍不覆盖（兼容 v0.4 的约定）。
  - `analyze --refresh` / upgrade 现在会同步更新摘要。
  - `doctor` 新增提示：`project.md 摘要不是最新分析；可运行 analyze --refresh`。
  - 新增回归断言：updated digest 出现在 project.md；人工补区 marker 保留。
- demo 验证：`profile.input_digest` = `project.md` 里的 digest；`doctor.analysis.stale=false`。

## 3. 仍然存在的设计边界

这些不是未发现的问题，而是目前不宣称支持/未实现的能力：

1. **行为验证**：demo 没测试框架，5 个 gate 只能证明 typecheck/lint/format/style/build；
   `check` 通过不等于功能行为正确。`doctor` 一直显示 `missing-test` warning。
2. **无 git**：demo 没有 `.git`，所以不能提供 commit/diff 证据，`source_unchanged` 只靠内容指纹。
3. **记忆是“提醒”不是自动注入**：角色 prompt/CONTRACT 指导 Agent 按需 `memory search`；
   没有自动召回、embeddings 或 repo-wiki 引用。
4. **交接上下文仍靠人/AI 写**：`progress.json` 与 `handoffs/` 提供结构化字段，但
   `context.md` 的“下一步”需要主动填写；`task checkpoint` 不会自动分析代码进度。
5. **无跨机器锁/owner 强校验**：owner 只是约定；两个开发者可同时编辑，Git 冲突靠人工。
6. **`task next` 是简单启发式**：依赖未 done 的会 blocked；没有真正调度器，也没有自动启动 subagent。
7. **`task delegate` 只创建 handoff**：不会启动外部 Agent/进程，需要宿主工具或人工执行。
8. **脱敏只是安全网**：正则可能漏掉自定义模式、也可能误伤普通文本；`logs sanitize` 只扫描 run 目录
   的 `.log/.md/.json/.txt`，不会改写源码、`context.md`、`task.json.last_check` 或 memory。
   共享前仍建议人工确认。
9. **无日志轮转/保留策略**：`logs/archive/` 预留但未实现；长项目会累积较多 run 日志。
10. **`project.md` 人工补区是唯一保留区**：如果在自动区手改内容，`analyze` 会覆盖；这是当前约定。
11. **文档历史**：README 的 v0.4–v0.6 段落保留了历史功能描述，但 v0.7 起明确标注已移除/仅历史。
    上游发布 URL 仍可能指向旧 tag；那是发布文档不是运行路径。
12. **`analysis` 输入 digest 不包含 `AGENTS.md` / `CLAUDE.md`**：这两类文件被有意排除，
    避免安装时 block 变化导致 analysis 一直 stale；若人工改了项目规则，需要 `analyze --refresh`
    或人工更新 `project.md` 人工补区，digest 不会主动提醒。

## 4. 本次验证命令/结果

- `python3 -m unittest discover -s tests`（原生 arm64 Python 3.11）：**64 tests OK**。
- `python3 harness.py --version`：`0.7.0`
- `python3 harness.py --project ../vue3-element-admin-master upgrade --dry-run`：
  `changed=0, removed=0, conflicts=0`（幂等）
- demo `status`：`kit_version=project_version=0.7.0`，`drift=[]`
- demo `doctor`：5 gates；`analysis.stale=false`；`logs.files_scanned=12, suspicious=0`；
  memory 0；task_count=1；任务 `complex-34e64099b0` 仍是 `checks_passed`（6 subtasks）
- 内置 skill/MCP 产物确认均已删除（`.opencode/skills`、`.harness/skills`、`.harness/mcp`、
  `.opencode/opencode.jsonc`、runtime 的 `mcp_server.py`）
- `opencode mcp list` → `No MCP servers configured`
- `.opencode` 仍有 9 个 harness agents + 4 个 `/harness-*` commands
- `bash -n install.sh` 通过
