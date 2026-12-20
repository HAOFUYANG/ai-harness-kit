# 工程协作契约

先阅读项目原有约定、`.harness/project.md`、`.harness/profile.json` 与相关的 `.harness/analysis/`；
按任务需要读取角色和工作流，避免一次加载全部文件。
项目已有具体规则优先于此通用模板。开始任务前明确目标、范围、可检验的验收和约束。

项目中 `roles/index.json` 的 `context_topics` 指明本角色需要读哪些 analysis 主题；
`workflows/index.json` 的 `roles` / `required_artifacts` 是工作流元数据。
不要用 `analysis/notes.md` 或 `project.md` 的人工区替代 `check` 的真实检查证据。

## 执行与上下文
- 快速任务直接实施并验证；复杂任务先维护 plan.md，逐阶段更新 context.md。
- 每个任务位于 `.harness/tasks/<id>/`；读取 brief.md、task.json 和历史证据后继续。
- 任务状态每次变化会自动刷新 `progress.auto.json`；用
  `python3 .harness/run.py task progress <id>` 查看派生进度、过期检查和下一步。
  它是 task.json 的投影，不是验收证据，不要把它当作完成证明。
- Loop：Observe → Plan → Act → Verify → Review。每轮记录假设、动作、证据、下一步。
- checks 通过表示机械检查通过，不等于业务验收；只有人工核验验收、交付物及子任务后才能 finish。
- Bug 修复先复现、定位根因；调研保留来源及日期，区分事实、推断和未知。
- 不把测试跳过、进程退出 0 或 Agent 自述作为交付成功的充分证据。
- 更新 Harness 自身用 `/harness-update` 或 `python3 .harness/run.py update ...`；不要手改
  `.harness/tasks`、`.harness/memory` 或受管文件解决冲突。升级后的 `protected_unchanged` 必须为 true。

## 记忆与交接
- 项目记忆在 `.harness/memory/`，它不是事实源，只是决策/教训上下文；引用时带 memory id。
- 开始任务按需运行 `python3 .harness/run.py memory search "<关键词>"`（默认只返回 active）；
  不要把整个 memory 一次加载。新经验用 `memory add` 进 candidate，确认后再 `memory approve`。
- 任务中断或换人时用 `task checkpoint <id> --summary ... --next ...` 写结构化进度；
  `task handoff <id> --by <你> --to <接手人> ...` 会追加 `handoffs/H-*.md` 并设置 owner。
- `progress.auto.json` 自动写入 state/next_actions；人工补充的 checkpoint 与它分开保存。
- `progress.json` / `handoffs/` 只是进度，不是通过证明；验证仍以 `check` 的 runs/last_check 为准。

## 角色与子 Agent
- 内置角色在 `.harness/roles/`，内置工作流在 `.harness/workflows/`；用户新增或覆盖的定义在
  `.harness/custom/{roles,workflows}/`。以 `roles/index.json` 与 `workflows/index.json` 的 `prompt` 为准。
- 工作流步骤可以用 `uses` 声明 skill、mcp、doc 等引用；这些只是引用声明，不是自动执行。
  宿主工具是否具备该 capability、是否允许调用，仍需按实际环境确认。
- 子任务必须写明目标、输入、依赖、负责文件、验收、输出路径；主 Agent 负责整合和复核。
- 并行修改使用独立 worktree 或互不重叠的文件所有权；不覆盖他人未提交改动。
- 原生子 Agent 仅在当前工具已支持、已启用且本次任务授权范围内调用。
- 不具备原生调度时，把 handoff.md 交给独立会话或同一 Agent 串行按角色执行，明确实际方式。
- 子 Agent 返回 result.md（成果/证据/风险/未决问题）；主 Agent collect 后再集成。

## 质量与交付
- 以项目实际 lint/test/build 命令为门禁，命令在 `.harness/config.json` 显式配置。
- 只执行受信任的项目命令；配置不是沙箱。不得自动放宽工具权限或绕过审批。
- 每轮有时限、总轮数上限和停滞检查；失败保留证据，阻塞时明确所需输入。
- 未经当前任务授权不部署、不发布、不发送外部消息、不提交密钥。
- 交付说明包含变更、原因、验证、限制和必要的回滚方式。
