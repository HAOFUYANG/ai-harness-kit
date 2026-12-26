# 工程协作契约

先读项目原有约定，再按当前 workflow 的 `context_policy` 读取。
上下文入口是 `python3 .harness/run.py task context <id> --role <role>`：它只做导航与摘要，
不是事实源。quick 只做最小按需检索，bugfix 沿复现→日志→根因→回归，complex 先调查边界、
架构、契约和风险再定向深读；starlink-task 由 developer 读取 workflow skill 后实现前端、后端或全栈改动，
经 QA 验证和 reviewer 独立审查；出现升级条件时提示改用 complex；信息不足时补读原文并记录假设。
项目已有具体规则优先于此通用模板。开始任务前明确目标、范围、可检验的验收和约束。
通用规范来自 `.harness/standards/`，具体要读哪些由 `task context` 的 `standards.must_read` 给出；
只读取当前 workflow / role 选中的文档，引用时注明文档路径和规则 ID。技术栈不匹配时只借鉴检查方法。

`roles/index.json` 与 `workflows/index.json` 是合并后的结构元数据，不替代原文；
不要用 `project.md` 的人工区替代 `check` 的真实检查证据。

## 执行与上下文
- 快速任务直接实施并验证；复杂任务先维护 plan.md，逐阶段更新 context.md。
- 每个任务位于 `.harness/tasks/<id>/`；读取 brief.md、task.json 和历史证据后继续。
- 按 `context_policy` 阅读；摘要或补读提示不能替代验收原文、失败日志和真实源码。
  quick 不因求快跳过验收/检查；信息不足时停下补读，不要用猜测填空。
- `task context` 省略 `--role` 时默认使用 `lead`（该 workflow 无 `lead` 时用其首个角色），
  并返回该角色参与的 `steps`、自动加载对应角色 prompt；需要换角色时显式传 `--role <角色>`。
- workflow 的 `required_evidence` 必须在 finish 前用
  `python3 .harness/run.py task evidence <id> <key> --source <...> --summary <...>` 记录；
  review_required 的工作流必须完成带 review.md 的子任务并 collect。
- 任务状态每次变化会自动刷新 `progress.auto.json`；用
  `python3 .harness/run.py task progress <id>` 查看派生进度、过期检查和下一步。
  它是 task.json 的投影，不是验收证据，不要把它当作完成证明。
- Loop：Observe → Plan → Act → Verify → Review。每轮记录假设、动作、证据、下一步。
- checks 通过表示机械检查通过，不等于业务验收；只有人工核验验收、交付物及子任务后才能 finish。
- Bug 修复先复现、定位根因；调研保留来源及日期，区分事实、推断和未知。
- 不把测试跳过、进程退出 0 或 Agent 自述作为交付成功的充分证据。
- `.harness/profile.json` 的 `verified` 来自配置/实测；`inferred` / `unknown` 只能当假设。
- 交付前写清改了什么、运行了什么、输出是什么、仍有什么风险；不得篡改 gate、测试、验收标准或配置来使检查通过。
- 更新 Harness 自身用 `/harness-update` 或 `python3 .harness/run.py update ...`；不要手改
  `.harness/tasks` 或受管文件解决冲突。升级后的 `protected_unchanged` 必须为 true。

## 标准与交接
- 通用规范装在各项目的 `.harness/standards/`；先看 `task context` 的 `standards.must_read`，只按当前 workflow / role 选读。
- 引用规范时写文档路径和规则 ID（如 API-001）；技术栈不匹配时只借鉴方法，不照搬实现约束。
- 只修改分配范围；范围外问题写入 context/result 交给主 Agent。scope 是协作约定，不是权限隔离，不能据此运行危险操作。
- 子任务输入只有 handoff.md 及其显式引用，输出 result.md；不要写原始聊天记录、密钥或 token。
- 看不到依赖结果或验收标准有歧义时先报告，不要自行扩大范围。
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
