# LongHorizon-Harness 源码分析

- **对象**：`LongHorizon-Harness-main/`（用户提供的 zip 解压，zip 注释中的 commit 为 `04d77b24e6d339efa2f96bf6d081c5b6089ed0c6`，对应 main 上 `2026-12-01` 的 "Update readme."）
- **版本**：`pyproject.toml` 为 `0.1.8`，与 README 最新 release 一致
- **分析方式**：静态阅读 `src/lh_harness`（56 个 Python 文件、约 20.8k 行）、测试、配置/文档与前端入口；只做了 `compileall` 语法检查，**没有运行真实模型任务**。下文结论均以源码为准，README 的产品宣传语会单独指出出入。
- **阅读范围**：核心包 `src/lh_harness`；`eval/` 是三个 benchmark 的冻结复现包（约 36 MB、1300+ 文件），不是新集成入口；README 自己也说明新集成应使用 `src/lh_harness`。

---

## 1. 一句话结论

LongHorizon-Harness 不是一个新的 agent runtime 或模型，而是围绕既有 CLI agent 的**三角色外层执行循环**：

> Manager（拆下一步） → Executor（在 GUI/CLI 中执行一个子任务） → Auditor（独立检查真实环境） → 记录可信状态/失败证据 → 下一轮

它真正的价值在 **prompt 契约 + 按角色重新构造上下文 + 可恢复的轮次账本 + supervisor/人工审批工程**，而不是某种强制性的程序验证。完成判定、状态更新、任务契约都是**自然语言文本**，由 Manager 维护、由 Auditor 报告背书，再用正则解析出路由和控制头。它是"LLM 自审 + 严格流程约束"，不是形式化 verifier。

---

## 2. 仓库结构

| 路径 | 内容 |
|---|---|
| [`src/lh_harness/manager.py`](LongHorizon-Harness-main/src/lh_harness/manager.py) | **核心**：2480 行，Manager→Executor→Auditor 循环、人工 gate、report 生成、resume 读取 |
| [`src/lh_harness/auditor_agent.py`](LongHorizon-Harness-main/src/lh_harness/auditor_agent.py) | 859 行，解析 Auditor 的三行控制头、完整性、验收约束、只读违规 |
| [`src/lh_harness/role_prompts.py`](LongHorizon-Harness-main/src/lh_harness/role_prompts.py) | 798 行，按角色/语言拼 prompt，并解析 Manager 的 `Next:` 路由与状态段 |
| [`src/lh_harness/prompt_texts.py`](LongHorizon-Harness-main/src/lh_harness/prompt_texts.py) | 角色指令原文（中英），包括任务契约规则、最终状态语义约束 |
| [`src/lh_harness/adapters/`](LongHorizon-Harness-main/src/lh_harness/adapters) | Claude Code / Codex / OpenCode / DeepSeek Harness 四种 CLI 适配器 |
| [`src/lh_harness/supervisor/`](LongHorizon-Harness-main/src/lh_harness/supervisor) | 2545 行 service + control bus：worker 进程、生命周期、停止/恢复、幂等命令 |
| [`src/lh_harness/dashboard/`](LongHorizon-Harness-main/src/lh_harness/dashboard) 与 [`webapi/`](LongHorizon-Harness-main/src/lh_harness/webapi) | 人工 gate、审批状态、FastAPI REST/WebSocket |
| [`frontend/`](LongHorizon-Harness-main/frontend) | React/Vite 工作台（`App.tsx` 约 2079 行）+ 一套 TS 展示逻辑 |
| [`tests/`](LongHorizon-Harness-main/tests) | 28 个测试文件、362 个 `test_` 函数；v0.1.8 release note 声称 458 项通过（参数化后） |
| [`eval/`](LongHorizon-Harness-main/eval) | OSWorld-V2、WeaveBench、Terminal-Bench 2.1 的冻结复现包，内含旧版 harness 副本 |

代码量分布：核心编排三件套（manager + supervisor + cli）约 7.4k 行；测试 344 KB；`assets/` 72 MB 主要是宣传视频。`eval/` 大量是上游 benchmark 的 vendored 代码，不是需要读的主干。

---

## 3. 一次运行怎么走

### 3.1 入口层次

```
lh-harness web / lh-harness run
        │
  ┌─────┴──────────────────────────────────────────┐
  │ lh-harness run --supervised ...                │  ← 独立 worker 进程
  │   src/lh_harness/cli.py::_run_command          │
  │     → manager.run(...)                          │
  │       → _run_impl(...)  ← 核心循环              │
  └────────────────────────────────────────────────┘
        │                           │
  RunSupervisor（webapi/server.py 进程内）     DashboardState / ControlBus
        │                           │
  runs/<run-id>/control/*       人工 gate、指令、approval
```

- `lh-harness run` 直接作为单进程运行，可选在同进程里启动内嵌 dashboard。
- `lh-harness web` 的 RunSupervisor 会用 `subprocess.Popen` 另外起 worker：`python -m lh_harness run ... --supervised --no-dashboard`，`cwd` 设为任务 workspace，`start_new_session=True`，并从环境里移除 Web 的 `LH_HARNESS_WEB_TOKEN`（[`service.py:1686-1811`](LongHorizon-Harness-main/src/lh_harness/supervisor/service.py#L1686)）。
- worker 的进度、审批、指令通过 run 目录下的 **append-only JSONL control bus** 与 API 进程交互：`control/commands.jsonl`、`command_receipts.jsonl`、`status.json`、`owner.json`（[`control_bus.py:464-482`](LongHorizon-Harness-main/src/lh_harness/supervisor/control_bus.py#L464)）。

### 3.2 核心循环（简化伪代码）

来自 [`manager.py:344-979`](LongHorizon-Harness-main/src/lh_harness/manager.py#L344)：

```text
rounds = 恢复的 rounds.jsonl（仅 --resume 时）
while round_index < round_budget:
    round_index += 1

    manager_prompt = 原始任务 + 任务契约 + 上一轮任务状态
                   + 所有历史 Auditor 报告 + harness 反馈 + 轮次预算
    manager_out = manager_agent.run_episode(manager_prompt)
    task_state, task_contract, report_refs = 正则抽取
    route = 解析 "Next: gui|cli|ask|done|blocked"

    switch route:
      done:
        仅当最近一份 Auditor 报告是 complete + clean + aligned 才接受
        否则记一轮 invalid_completion 反馈并继续
      blocked / ask / invalid:
        记一轮，走人工 gate / 继续
      gui / cli:
        executor_prompt = 任务 + 契约 + 状态 + 本轮计划 + 被引用的历史审计报告
        executor_out = executor_agent.run_episode(executor_prompt)
        auditor_prompt = 任务 + 契约 + 状态 + 本轮计划 + executor_out + 相关报告
        auditor_out = auditor_agent.run_episode(auditor_prompt)
        解析/规范化 auditor 控制头（必要时额外发一次 format repair）
        记录 ManagedRound

    人工 gate（每轮结束）
结束 → 按 completion_satisfied / abort_reason 生成 final_response 与 report.json
```

### 3.3 路由与完成门

Manager 只能输出五种路由：`Next: gui`、`Next: cli`、`Next: ask`、`Next: done`、`Next: blocked`，解析代码见 [`role_prompts.py:481-535`](LongHorizon-Harness-main/src/lh_harness/role_prompts.py#L481)。解析对反引号/粗体/中英文冒号有容错，但只认行首、明确分隔的写法，`Next: done later` 这类会被判无效。

**`done` 不是 Manager 一句话就能通过**：[`manager.py:525-563`](LongHorizon-Harness-main/src/lh_harness/manager.py#L525) 会调用 [`_latest_auditor_is_clean_complete`](LongHorizon-Harness-main/src/lh_harness/manager.py#L1522)，要求最近一份有效 Auditor 报告同时满足：

- `Status / 状态: complete`
- `Integrity / 完整性: clean`
- `Contract audit / 契约审计: aligned`

否则 harness 会合成一份 `invalid_completion` 反馈，作为下一轮 Manager 的纠错信号。最终 `report.json` 的 `status` 只有 `complete`、`incomplete`、`blocked`、`failed`、`cancelled`（[`manager.py:1537-1585`](LongHorizon-Harness-main/src/lh_harness/manager.py#L1537)）。

### 3.4 失败与超时处理

- **Manager 超时**：合成一个 `Next: invalid` 轮，保留已有状态，走 gate 后下一轮 Manager 可以重试。
- **Executor / Auditor 超时**：把该轮记为失败证据，下一轮 Manager 从真实 workspace 重新开始；不会因为一次超时直接判任务失败。
- **Provider 级错误**（鉴权、额度、429、网络、模型不可用等）：经过 [`provider_errors.py`](LongHorizon-Harness-main/src/lh_harness/provider_errors.py) 分类，abort 整个 run，abort_reason 形如 `provider_*`。
- **Auditor 控制头缺失/写错**：先发一次 **format repair**（只修格式、不许用工具），再验证；仍不合法则合成 `Status: blocked / Integrity: suspect / Contract audit: unknown` 的报告。
- **只读违规**（Claude 的后验快照发现 workspace 被 Auditor 改动）：报告被强制降级为 `blocked / violation / unknown`。
- **连续失败**：默认 3 轮（`LH_HARNESS_DASHBOARD_FAILURE_LIMIT`）连续 invalid route / 被拒绝的完成 / episode error 就触发人工 Review gate。

### 3.5 人工 gate

每个 round 结束调用 [`_human_gate`](LongHorizon-Harness-main/src/lh_harness/manager.py#L1079)。Dashboard 侧规则在 [`dashboard/gate.py`](LongHorizon-Harness-main/src/lh_harness/dashboard/gate.py) 与 [`dashboard/rules.py`](LongHorizon-Harness-main/src/lh_harness/dashboard/rules.py)：

- `completed`：任务完成，是否继续加轮次
- `max_rounds`：轮次用完，是否继续
- `needs_input`：Manager 说 `Next: ask`，带上它的问题与可选答案
- `needs_human`：Manager 说 `blocked`
- `repeated_failure`：连续失败

人可以选择 stop/continue、附加自由文本指令、追加轮次。**回答与指令会进入下一轮 Manager prompt**，因此"问人"不是 Executor 的职责。没有 dashboard/hook 时，`ask` 会直接结束为 `needs_human_input`；`done` 直接结束；`blocked` 直接结束。默认最多 25 轮（`MAX_ROUNDS=1000` 是硬上限），每轮超时可由 `.lh-harness/config.toml` 配。

结束时会由 **final_response 角色**（默认复用 Manager 的 agent/model）从"已验证状态"写一段用户可读的最终回复；超时默认 clamp 到 60–180 秒（可显式配 `final_response` timeout），且回复失败不撤销已完成审计（[`manager.py:1356-1461`](LongHorizon-Harness-main/src/lh_harness/manager.py#L1356)）。

---

## 4. 角色上下文设计（最有价值的部分）

三角色**每次都是全新的 CLI 子进程 / 全新上下文**。状态不靠聊天历史传递，而靠 harness 重新拼 prompt。角色输入是一张"按信任等级剪裁"的上下文表：

| 角色 | 看到什么 | 看不到什么 / 限制 |
|---|---|---|
| **Manager** | 原始任务；稳定 `Task contract`；上一轮 `Current task state`；**所有**历史 Auditor 报告（每个 5k 字符截断、总共默认 100k 字符）；harness 的协议纠错反馈；当前轮次预算 | 不见 Executor 原始输出、不由它动手执行；prompt 明令不能改文件/跑命令 |
| **Executor（GUI/CLI）** | 原始任务；契约；Manager 维护的状态；本轮子任务计划；**仅 Manager 通过 `round_XXX` 引用的相关 Auditor 报告**（默认 60k 字符）；workspace 根路径 | 不拿全量历史；不能再全局重新规划；只能在当前子任务范围内行动 |
| **Auditor（GUI/CLI）** | 原始任务；契约；状态（背景）；本轮子任务；Executor 自然语言输出（默认 24k 字符截断）；相关报告；独立证据边界说明 | Executor 输出只是 claim，必须自行读文件/看界面/跑测试；要按 3 行控制头 + 验收约束反查格式输出 |
| **Final response** | 原始任务、轮次、状态、operator 追加指令 | 只是写总结，不执行工具 |

关键实现：

- "所有历史 auditor 报告"是"**历史审计原文**"，不是 Executor 自述；这是"verified state"的信任来源。
- "related auditor reports"依赖 Manager 在计划里写 `Related audit reports: round_003 …`，正则抽 `round_\d+`（[`role_prompts.py:631-695`](LongHorizon-Harness-main/src/lh_harness/role_prompts.py#L631)）。这既节省上下文，也意味着**选错引用会让 Executor 丧失关键上下文**。
- 状态载体是自然语言的两个段：`Current task state:` 与 `Task contract:`；Manager 每轮重写，正则抽取失败时保留上一轮的值（[`role_prompts.py:617-658`](LongHorizon-Harness-main/src/lh_harness/role_prompts.py#L617)）。
- Prompt 写得非常"防作弊"：`FINAL_STATE_SEMANTIC_GUARD` 要求完成必须落在真实被消费的 state carrier（已保存的文件、应用状态、数据库等），不能拿截图、日志或自然语言说明替代；验收约束要回到原题；不能把最终状态约束偷偷降级。见 [`prompt_texts.py`](LongHorizon-Harness-main/src/lh_harness/prompt_texts.py) 的 `FINAL_STATE_SEMANTIC_GUARD`、`TASK_CONTRACT_RULES`。
- **Context 刷新是对的**：四类角色的历史都被截断（5k/60k/100k 等），不会无限膨胀；与 DSH 自身 session 无关，适配器每次都新建 CLI 调用。

但必须指出：所谓 "独立审计" 是**结构上的独立**（独立上下文、独立调用、通常只读），不是程序意义上的独立证明：

- 同一个模型默认可以同时做 Manager/Executor/Auditor，错误相关性无法消除。
- 完成后只做正则控制头解析 + 约束反查文本，没有可执行的 assertion 或外部 verifier；最终正确性仍是 LLM 判断。
- 完成门只看"最近一份 Auditor 报告"的三行头，而正文是否真的支持每一项，仍要由 Manager 在下一轮读（LLM 读）。

---

## 5. 状态、持久化与恢复

### 5.1 落盘布局（大约）

以 `--runs-root` 默认 `./.lh-harness/runs`、`<run-id>` 为例（由 [`cli.py:1593-1636`](LongHorizon-Harness-main/src/lh_harness/cli.py#L1593) 推导）：

```
.lh-harness/runs/<run-id>/
├── control/                    # RunSupervisor / ControlBus
│   ├── owner.json  status.json
│   ├── commands.jsonl  command_receipts.jsonl
│   └── .control.lock
├── worker.log
├── tmp/
│   ├── prompts/                # 每次 role episode 的唯一 prompt 文件
│   └── dsh-home/               # DeepSeek Harness 的隔离 DSH_HOME（run 级）
├── lh_harness/                 # log_dir
│   ├── report.json
│   ├── role_orchestration/
│   │   ├── events.jsonl        # 追加式事件流
│   │   ├── rounds.jsonl        # 每轮 ManagedRound 账本（resume 用）
│   │   ├── rounds/round_001/   # manager_input/plan、task_state/contract、
│   │   │                       # executor_prompt/output、auditor_input/report、
│   │   │                       # final_response.txt、*_raw_trajectory.jsonl 等
│   │   ├── final_response.txt
│   │   ├── orchestration_transcript.txt
│   │   └── report.json
│   ├── manager_episodes/  gui_executor_episodes/ ...  # 每个 role 的完整 episode 记录
│   └── *_raw_trajectory.jsonl  # live 轨迹
└── harness/orchestration/     # 同步到"环境"里的极小副本（report + transcript + rounds）
```

`Round` 的数据结构是 [`types.py:92-104`](LongHorizon-Harness-main/src/lh_harness/types.py#L92) 的 `ManagedRound`，每轮保存 plan/executor_output/auditor_report/harness_feedback/task_state/task_contract/状态字典。`rounds.jsonl` **append-only**，resume 时同一个 `round_index` 取最后一条记录（[`manager.py:2266-2300`](LongHorizon-Harness-main/src/lh_harness/manager.py#L2266)）。

### 5.2 "checkpoint" 到底指什么

README 说 "checkpoint accepted progress or recover"。代码里：

- 可信进度 = Manager 在 `Current task state` 里根据 Auditor 报告写下的自然语言状态；是**语义检查点**，不是文件系统快照。
- **没有发现 Executor 层的 workspace snapshot / rollback**。一旦 Executor 改坏了文件，harness 不会自动还原。
- 唯一 `snapshot_workspace` 在 [`adapters/claude_permissions.py:105-200`](LongHorizon-Harness-main/src/lh_harness/adapters/claude_permissions.py#L105)，是 Claude Auditor 执行前后对 workspace 的哈希清单比对；发现改动只把审计判成 `blocked/violation/unknown`，**`verifier_workspace_restored` 始终是 False，也没有实际恢复实现的函数**。它是对 Auditor 的只读 guard，不是对任务的 checkpoint。
- `--resume` 也是"从轮次账本继续规划"，不是回滚：workspace 保持上次的状态，只恢复 rounds 与最后状态，`round_budget = last_round + max_rounds`，即续跑时 max_rounds 是**额外**的轮次。

这是一个重要的认知落差：该框架最擅长"避免把没验证的 claim 当完成"，而不是"事务化地撤销错误操作"。

### 5.3 恢复与生命周期

- supervisor 用 file lock 做跨进程幂等（`create_run` 带 idempotency key），owner/status 持久化；`stop` 是优雅终止、`abort` 升级为强制终止；只有 terminal 状态的 run 才能 resume，且要经过 owner 验证。
- runner 退出时的 report 状态、CLI 退出码由 `completion_satisfied` 决定；即使 worker 崩溃，`manager.run` 的外层 crash guard 也会写一个 terminal failure report（[`manager.py:128-165`](LongHorizon-Harness-main/src/lh_harness/manager.py#L128)）。
- 所有对外写文件大量使用 anchored descriptor、`O_NOFOLLOW`、拒绝 symlink / hardlink、限制大小；这是这个项目工程化投入最大的地方之一，见 `supervisor/control_bus.py`、`utils/run_boundary.py`。
- Web API：创建/列出 runs、snapshot/events、WebSocket stream、round artifacts、trajectory、instructions、approval resolve、abort/stop/resume、status、command receipt 等。

---

## 6. 后端适配层

### 6.1 统一接口

[`adapters/base.py`](LongHorizon-Harness-main/src/lh_harness/adapters/base.py) 的 `AgentAdapter` 只有一个方法：

```python
async def run_episode(prompt, env, budget, live_trajectory_path=None) -> EpisodeResult
```

[`adapters/cli_agent.py`](LongHorizon-Harness-main/src/lh_harness/adapters/cli_agent.py) 的 `CommandAgentAdapter` 负责：

- 每次生成不重名的 prompt 文件（run 级目录 + role/round + uuid），把 prompt 写入后 `cd <workspace> && <command>`；
- 通过 `env.exec(timeout=...)` 调 shell，返回 `EpisodeResult`；把 stdout/stderr/stdout 大小、exit_code、终止原因、secrets 脱敏记录在 metadata；
- 从 CLI 的 JSON/stream 输出归一化 `assistant_visible_output`（每种后端一套 parser，见 [`agent_logs.py`](LongHorizon-Harness-main/src/lh_harness/agent_logs.py)）；
- 在 prompt 末尾追加 "Harness-owned paths (off limits)" 提示（只是文字提示，不是强制隔离）。

每种后端只是构造不同的 `command_template` + 输出 parser。`AgentAdapter` 是 Protocol：自己实现 `run_episode` 也能接入。

### 6.2 四种后端的差异（决定隔离强度）

| 后端 | 调用形态 | 角色隔离的实现 | GUI/MCP/其他 |
|---|---|---|---|
| **Claude Code** | `claude --print --output-format stream-json --verbose --dangerously-skip-permissions --strict-mcp-config …` | 按 role 设置 `--disallowedTools`：manager/final_response 禁 Bash/Write/Edit/Agent/mcp；auditor 禁 Write/Edit/NotebookEdit/Agent；executor 只禁 Agent。Auditor 另外做 snapshot 前后比对。**Bash 对 auditor 仍可用**，所以是后验检测而非硬沙箱 | `--mcp-config` 可选，插件支持 |
| **Codex** | `codex exec --json --skip-git-repo-check …`；默认 `--dangerously-bypass-approvals-and-sandbox` | **没有按角色的工具/沙箱隔离**，role 参数甚至没有传入 CodexAdapter，主要靠 prompt | 通过 `-c` 覆写 MCP；无插件则 CLI 自己决定权限 |
| **OpenCode** | `opencode run --format json --yolo --model …` | **没有角色隔离**，角色只写进 metadata；`--yolo` 全部批准 | 不支持 harness 的 MCP 配置加载路径；可改 provider base URL |
| **DeepSeek Harness** | `dsh --profile headless --patch <model-patch> <prompt>` | 构造命令时注入 `DSH_PERMISSION_MODE`：`read-only`（manager/final_response/gui_auditor/cli_auditor/auditor_format_repair）/ `workspace-write`（gui/cli executor）；同时注入 run 级 `DSH_HOME` | 无 GUI/MCP；`add_dirs` 直接报错；无 reasoning effort 支持 |

> 上表的"读只读"对 Claude 是"工具禁用 + auditor 快照"，对 DSH 是 DSH 自己的 permission mode（本仓库只是设置环境变量），对 Codex/OpenCode 基本只有 prompt 约束。**如果你把任务跑在真实桌面/真实用户目录，这点比 prompt 工程质量更值得先确认。**

`agent_registry.AGENT_SPECS` 也明确标了 capability：Claude = `cli, gui, mcp, role_isolation`；Codex = `cli, gui, mcp`；DSH = 仅 `cli`；OpenCode = 仅 `cli`（[`agent_registry.py:70-121`](LongHorizon-Harness-main/src/lh_harness/agent_registry.py#L70)）。其中 DSH 的 `reasoning=None`、`normalise_reasoning_effort(..., agent_id="deepseek_harness")` 会拒绝一个非空 effort。README 里提到的"所有角色支持 reasoning effort"不适用于 DSH。

### 6.3 DeepSeek Harness 适配器细节（重点）

[`adapters/deepseek_harness.py`](LongHorizon-Harness-main/src/lh_harness/adapters/deepseek_harness.py) + [`adapters/deepseek_runner.py`](LongHorizon-Harness-main/src/lh_harness/adapters/deepseek_runner.py)：

1. **命令构造**：`CommandAgentAdapter` 的 shell 命令大致为

   ```sh
   DSH_HOME=<run>/tmp/dsh-home DSH_PERMISSION_MODE=<mode> \
   DEEPSEEK_API_KEY=... [DEEPSEEK_BASE_URL=...] \
   <python> -m lh_harness.adapters.deepseek_runner \
     --binary <dsh> --prompt <prompt.md> --model <model>
   ```

   `dsh` 的解析优先 `LH_HARNESS_DSH_BINARY`，否则 PATH 里找（[`utils/agent_cli.py`](LongHorizon-Harness-main/src/lh_harness/utils/agent_cli.py)）。

2. **runner 做的事**（`deepseek_runner.py:45-90`）：
   - 读取 prompt 文件；
   - 在 prompt 旁写 `*.dsh-model-patch.yml`，内容为 `- id: agent-default-model / config: provider: deepseek-official / model: "<model>"`；
   - 执行 `dsh --profile headless --patch <patch> <prompt 正文>`；
   - 用 `subprocess.run(stdout=PIPE, text=True)` 收集全部输出；
   - 无论成功失败，都往 stdout 写**一行** `{"type":"dsh.result","text":"...","is_error":bool,"exit_code":n}`（必要时带 `error`），Unicode 以 JSON 转义保证旧编码终端安全。

3. **harness 侧的日志解析**：`agent_logs.detect_format` 看到 `dsh.result` 即标记为 `deepseek_harness_jsonl`，`visible_output` 取最后一条 `dsh.result.text`，trajectory 里只有一条 `result` step（[`agent_logs.py:59-96`](LongHorizon-Harness-main/src/lh_harness/agent_logs.py#L59)、[`agent_logs.py:226-266`](LongHorizon-Harness-main/src/lh_harness/agent_logs.py#L226)）。所以 README 说的"只拿到最终答案，无中间工具事件"由代码证实。

4. **已知限制（代码层面）**：
   - prompt 正文是 dsh 的 **位置参数**，会在进程参数表里可见（README 已承认）；
   - `subprocess.run` 无 streaming/timeout：**运行期间 dashboard trajectory 看不到中间事件**，只在结束后有一行结果；超时只能靠外层的 `env.exec` 进程组 kill；
   - 没有 per-role DSH_HOME：`dsh-home` 是从 prompt 目录父目录推出的 **run 级共享**目录；
   - 没有对 DSH 审计员做快照差分 guard（只有 Claude 适配器有）；`read-only` 完全依赖 DSH 对 `DSH_PERMISSION_MODE` 的执行；
   - 不支持 `mcp_add_dirs`（如 `--mcp-add-dir` 非空，构造适配器时直接 `ValueError`）；
   - 没有 GUI/computer-use、没有 MCP 配置、没有 reasoning effort；
   - 模型 provider 固定为 `deepseek-official`，只有 base URL/API key 通过环境变量换端点。
   - 这些都与 README "phase 1 CLI-only" 的说法一致，但若你想把跑在桌面 App 里的 DSH 直接拿来当后端，要清楚它用的是 **npm 的 `dsh` CLI + headless profile**，不是当前 DSH Web GUI 会话。

---

## 7. 工程化：可靠性投入在哪里

这部分是这个仓库超出"prompt 合集"的地方，也是 0.1.8 release notes 的主线。

1. **Supervisor 与 worker 分离**：有 run-level 状态机（`creating → starting → running → waiting_approval → stopping → terminal`，[`supervisor/lifecycle.py`](LongHorizon-Harness-main/src/lh_harness/supervisor/lifecycle.py)）、owner/status 持久化、进程组、跨进程文件锁、幂等创建/停止命令（command_id + receipt）。
2. **ControlBus 的 append-only 设计**：浏览器断开/API 重启不丢人工操作；receipts 是命令是否生效的终裁；有 revision 冲突检测。
3. **审批恢复**：v0.1.8 专门修了 resume 后审批 `managed=false` / HTTP 409 的问题。
4. **安全/路径防逃逸**：所有 run 路径读写几乎都走 anchored fd、`O_NOFOLLOW`、拒绝 symlink 和 hardlink；`run_boundary.py` 检查 run/log/round/role 的目录边界；Web 只允许白名单 raster 类型内联显示 agent 生成的 artifact，其他一律下载；非 loopback 必须 token。
5. **prompt/输出大小限制**：prompt history、auditor 输出、trajectory、events 都有字符/字节/条数限制；trajectory 的 live writer 也是 nofollow。
6. **状态与报告语义有单一出口**：`ManagedRound`、`_final_report`、supervisor `canonical_lifecycle_status`、`completion_satisfied` 与 `completion_authority` 分开。
7. **测试与评测**：362 个测试函数（我本地未跑，缺 pytest/fastapi 等依赖）；release notes 说 458 Python + 61 frontend passed；`eval/` 是三套 benchmark 的固定脚本，不是单元测试。

相应地，代码复杂度也高：manager / cli / supervisor service 都是两三千行的单体；大量防御性分支、双份运行时（新 `src/lh_harness` 与 eval 里的旧 `cua_harness`/`Harness` 副本）对维护是成本。`eval/` 里还有 OpenClaw 适配的残留代码，但当前主包只列了四种 adapter。

---

## 8. 评测部分怎么读

- `eval/OSWorldv2-harness`：OSWorld-V2 需要 Linux / KVM / Docker / 150 GB 磁盘量级 / 自托管 GitLab / HF gated dataset；里面有完整的 `OSWorld-V2` 上游副本和 `cua-harness` 旧副本。
- `eval/WeaveBench-harness`、`eval/TB-harness`：分别对 WeaveBench、Terminal-Bench 2.1 的冻结复现；TB 需要 conda 环境与数据集（数据不随仓库带）。
- README 的 benchmark 结果（WeaveBench 51.8→80.7、OSWorld 2.0 2.8→8.3、Terminal-Bench 69.7→77.2，均为 Qwen 3.7-Plus + Claude Code 后端）是**作者自报**，我没有复现实验；且这些结果里包含了评测脚本（verifier）本身的作用，不能直接当作 `lh-harness` 在任意任务上的提升承诺。
- 重要的提醒：**benchmark 里有外部 verifier / 打分器**，而日常使用 `lh-harness run` 时没有外挂 verifier，完成判断完全来自三角色; 两者不是同一个"判题强度"。

---

## 9. 我的评估

### 优点

- **概念清晰且真的落到了代码**：Manager/Executor/Auditor 三角色、per-role agent/model、fresh context、audited state 都是运行时事实，不只是 prompt 文案。
- **上下文工程讲究**：Manager 看审计原文、Executor 只看引用的历史、Auditor 只审当前子任务，并给每个角色不同的"视野"和证据边界；这比把所有历史塞给一个 agent 更省、更不容易自欺。
- **账本与恢复是做在工程里的**：append-only round ledger、events、report、resume、人工 gate、command receipt、幂等与崩溃后 terminal report，而不是"跑完就丢"。
- **后端抽象薄而清晰**：`AgentAdapter` 一个方法；加一种 CLI 主要是 command template + 输出解析。
- **安全工程量异常大**：对 symlink/权限/大小/无限状态做了大量防御；如果要在真实用户目录跑 agent，这些设计很有参考价值。

### 代价 / 风险

1. **验证仍是 LLM 自审**。没有可执行 assertion，没有强制原题约束的结构化 schema；控制头是正则，正文是否真的支持每一约束靠人/模型。默认三角色可同模型同后端，独立性有限。
2. **"checkpoint" 不是事务**。没有 executor workspace 的 snapshot/rollback；resume 只是接着记轮账。不要在不可逆的文件系统/生产系统上把它当作事务保护。
3. **安全隔离因后端而异**。Codex/OpenCode 默认 bypass/yolo，Claude 靠 deny-list（auditor 还有 Bash）+后验快照，只有 DSH 用 permission mode、且依赖 DSH 实现；本地环境本身没有额外隔离。不可信任务应放在 VM/容器里。
4. **成本与延迟**。每轮至少 3 次 LLM 调用（+ format repair、最终回复），默认 25 轮；manager 每轮可能携带 100k 字符历史；executor 单次默认 30 分钟。它是为"几十小时的长任务"设计，不适合短任务。
5. **DSH 集成是 phase 1**。无流式、无中间事件、prompt 进 argv、无 GUI/MCP、无 reasoning effort、无 DSH 审计快照 guard；当前只适合 CLI 任务和实验性集成。
6. **维护性**。大量最大模块 2000+ 行，防御代码与提示协议叠在一起；协议解析/状态语义的改动容易波及多个位置。

### 适合 / 不适合

- **适合**：多轮、可独立复核的真实环境任务（网页/桌面操作、文件处理、项目管理、文档产出等）；任务失败代价可控、有 VM 或工作区隔离；需要"完成必须被证据坐实"并不是单轮一把梭；希望用比单 agent 更稳的 outer loop，且愿意付多模型 token。
- **不适合**：一次性的简单任务；无隔离的真实生产环境；要求严格安全只读审计、或严格要求"出错可撤销"的任务；没有可观察证据的"是否完成"任务（还是会退化成 LLM 互评）。

### 对我/DSH 的可借鉴点

1. 把"**持久任务契约 + 已验证状态**"当成一等公民而非聊天记录；并让每轮从原题重建。
2. **证据门控完成**：`done` 必须引用 clean/complete/aligned 的审计，完成权不收归 Executor。
3. **三角色上下文预算差异化**：Manager 看审计原文，Executor 只看被引用的报告，Auditor 只审当前子任务。
4. **resume 账本**：append-only rounds + events + receipts，失败/超时是可恢复的轮次，而不是丢失上下文。
5. DSH 侧若继续对接：值得利用 DSH 的 `permission_mode` 把 manager/auditor 锁成 read-only；后续要补的是 streaming / 中间事件 / MCP / reasoning effort 与更严格的审计 guard。

---

## 10. 精读顺序（如果你想自己看代码）

1. [`types.py`](LongHorizon-Harness-main/src/lh_harness/types.py) — 数据模型全集（200 行）
2. [`role_prompts.py`](LongHorizon-Harness-main/src/lh_harness/role_prompts.py#L43) 的 `build_role_*` 与 `parse_role_manager_next_step` + [`prompt_texts.py`](LongHorizon-Harness-main/src/lh_harness/prompt_texts.py) 的 `MANAGER_INSTRUCTIONS` / `FINAL_STATE_SEMANTIC_GUARD`
3. [`manager.py`](LongHorizon-Harness-main/src/lh_harness/manager.py#L344) 的 `_run_impl`（循环主体），再看 `_human_gate`、`_final_report`
4. [`auditor_agent.py`](LongHorizon-Harness-main/src/lh_harness/auditor_agent.py#L182) 的 `audit_report_from_episode_result`、`parse_audit_report`
5. [`adapters/cli_agent.py`](LongHorizon-Harness-main/src/lh_harness/adapters/cli_agent.py) → [`adapters/deepseek_harness.py`](LongHorizon-Harness-main/src/lh_harness/adapters/deepseek_harness.py) → [`adapters/deepseek_runner.py`](LongHorizon-Harness-main/src/lh_harness/adapters/deepseek_runner.py)
6. [`supervisor/service.py`](LongHorizon-Harness-main/src/lh_harness/supervisor/service.py#L1371) 的 `_worker_command` / `_launch_worker`，[`dashboard/gate.py`](LongHorizon-Harness-main/src/lh_harness/dashboard/gate.py)
7. [`tests/test_deepseek_harness_adapter.py`](LongHorizon-Harness-main/tests/test_deepseek_harness_adapter.py)、[`tests/test_deepseek_runner.py`](LongHorizon-Harness-main/tests/test_deepseek_runner.py) 验证 DSH 适配器行为

> 备注：`compileall` 已通过（仅语法/编译检查）；我的环境没有装 pytest/fastapi，因此未复跑 362 个测试。真实 DSH 调用需要另行安装 npm CLI 与 API key。
