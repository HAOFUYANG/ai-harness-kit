# 工程协作契约

先读项目原有约定，再按当前 workflow 的 `context_policy` 读取。
上下文入口是 `python3 .harness/run.py task context <id> --role <role>`：它只做导航与摘要，
不是事实源。编码任务只有 `starlink-task-quick`（最小按需：只读 `must_read`，信息足够时形成方案后
可直接自主开发，只有遇到不确定或需要取舍时再向用户提问）与 `starlink-task-complex`（先调查边界、
架构、契约和风险并编写 `plan.md`，**必须先获得用户对开发方案的明确确认后才能开始开发**，确认后
用 `task approve-plan` 记录，按 `steps` 分工并独立审查）；产品 / 技术调研用 `research`。quick 出现
升级条件时用 `task reclassify` 切到 complex；信息不足时补读原文并记录假设。
如果收到的消息以 `/starlink-task-quick`、`/starlink-task-complex`、`/harness-research`、
`/harness-update`、`/starlink-init` 开头（例如 `opencode run` 不会展开的斜杠命令），先读取对应
命令文件（项目 `.opencode/commands/<name>.md` 或全局命令目录），把其余文字当作 `$ARGUMENTS`，
严格按其 `task new` → `task context` → `check` → `finish` 流程执行，不要绕过 Harness 任务记录。
项目已有具体规则优先于此通用模板。开始任务前明确目标、范围、可检验的验收和约束。
阅读分层：`must_read` 一定要读；`optional_read` 与 `reference_reads` 只在需要参考时读；
`deferred_reads` 与未列出的文件默认不读。workflow 的步骤与上下文策略在 `task new` 时已内嵌进
`brief.md`，`task context` 不再把单独的 workflow prompt 列为 `must_read`（需要原文时读
`optional_read` 中的 workflow 文件）。通用规范来自 `.harness/standards/`，具体要读哪些由
`task context` 的 `standards.must_read` 给出；`standards.optional_read` 仅作参考。
引用规范时注明文档路径和规则 ID；技术栈不匹配时只借鉴检查方法。

角色与工作流原文分别在 `.harness/roles/` 与 `.harness/workflows/`（自定义定义在 `.harness/custom/`）；
不要用 `project.md` 的人工区替代 `check` 的真实检查证据。

## 执行与上下文
- 快速任务：信息足够、需求明确时形成实现方案后可直接自主开发，无需等待用户确认；遇到需求或约束
  不确定、多个可行方案取舍、高风险或升级条件时先向用户提问/记录假设，不要猜测。非交互运行禁止调用
  question 等交互提问工具，需要提问时直接把问题作为回复输出并结束本轮。
- 复杂任务：先维护 `plan.md`，逐阶段更新 `context.md`；在开始实现前向用户展示开发方案并请求明确
  确认，用户未确认前不得进入实现，也不得伪造确认。非交互运行禁止调用 question 等交互提问工具，
  无法取得确认时应直接把方案与确认请求作为回复输出，停在方案阶段并报告等待确认。
  确认后运行 `python3 .harness/run.py task approve-plan <id> --confirmed-by <确认人/来源>`；若
  `plan.md` 后续变化，原确认失效，需重新请求确认。未确认的复杂任务不能通过 `check`。
- 每个任务位于 `.harness/tasks/<id>/`；读取 brief.md、task.json 和历史证据后继续。
- 按 `context_policy` 阅读；摘要或补读提示不能替代验收原文、失败日志和真实源码。
  quick 不因求快跳过验收/检查；信息不足时停下补读，不要用猜测填空。
- `task context` 省略 `--role` 时默认使用 `lead`（该 workflow 无 `lead` 时用其首个角色），
  并返回该角色参与的 `steps`、自动加载对应角色 prompt；需要换角色时显式传 `--role <角色>`。
- workflow 的 `required_evidence` 必须在 finish 前用
  `python3 .harness/run.py task evidence <id> <key> --source <...> --summary <...>` 记录。
- 任务状态每次变化会自动刷新 `progress.auto.json`；用
  `python3 .harness/run.py task progress <id>` 查看派生进度、过期检查和下一步。
  它是 task.json 的投影，不是验收证据，不要把它当作完成证明。
- Loop：Observe → Plan → Act → Verify → Review。每轮记录假设、动作、证据、下一步。
- checks 通过表示机械检查通过，不等于业务验收；只有人工核验验收与交付物后才能 finish。
- Bug 修复先复现、定位根因；调研保留来源及日期，区分事实、推断和未知。
- 不把测试跳过、进程退出 0 或 Agent 自述作为交付成功的充分证据。
- `.harness/profile.json` 的 `verified` 来自配置/实测；`inferred` / `unknown` 只能当假设。
- 交付前写清改了什么、运行了什么、输出是什么、仍有什么风险；不得篡改 gate、测试、验收标准或配置来使检查通过。
- 更新 Harness 自身用 `/harness-update` 或 `python3 .harness/run.py update ...`；不要手改
  `.harness/tasks` 或受管文件解决冲突。升级后的 `protected_unchanged` 必须为 true。

## 标准与交接
- 通用规范装在各项目的 `.harness/standards/`；先看 `task context` 的 `standards.must_read`，只按当前 workflow / role 选读。
- 引用规范时写文档路径和规则 ID（如 API-001）；技术栈不匹配时只借鉴方法，不照搬实现约束。
- 只修改任务范围内文件；范围外问题写入 `context.md` 或交付说明，不要自行扩大范围。
- 验收标准有歧义或缺少必要信息时先报告，不要用猜测填空。
- `task finish` 前必须由负责人确认业务验收，并把确认人或来源写入 `--confirmed-by`。交互会话中
  由负责人明确确认后填写；非交互 / 自动化运行无法获得人工确认时不要伪造确认，如实填写
  `auto:<模型>` 等标识并在 `--summary` 中说明这是自动化验收、未经人工确认。
- 方案确认与业务验收确认是两个独立门禁：`task approve-plan --confirmed-by` 只表示同意开发方案
  （`plan_approval.confirmed_by`），`task finish --confirmed-by` 表示业务验收确认，二者不得互相替代；
  非交互运行的最后交付仍按上一条填写 `auto:<模型>`。
- 任务中断或换人时用 `task checkpoint <id> --summary ... --next ...` 写结构化进度；
  `task handoff <id> --by <你> --to <接手人> ...` 会追加 `handoffs/H-*.md` 并设置 owner。
- `progress.auto.json` 自动写入 state/next_actions；人工补充的 checkpoint 与它分开保存。
- `progress.json` / `handoffs/` 只是进度，不是通过证明；验证仍以 `check` 的 runs/last_check 为准。

## 角色与引用
- 内置角色在 `.harness/roles/`，内置工作流在 `.harness/workflows/`；用户新增或覆盖的定义在
  `.harness/custom/{roles,workflows}/`。以对应的 `.md` 或 custom `.json` 原文为准。
- 工作流步骤可以用 `uses` 声明 skill、mcp、doc 等引用；这些只是引用声明，不是自动执行。
  宿主工具是否具备该 capability、是否允许调用，仍需按实际环境确认。
- 多角色协作在同一个会话内按 `steps` 顺序推进；需要并行时由调用方自行保证文件所有权互斥，不覆盖他人未提交改动。

## 质量与交付
- 验证命令由项目识别结果（`.harness/profile.json`，Java/Python/Node/前端按项目真实配置探测）生成并写入 `.harness/config.json`，可按项目实际调整；`build` 不在内置工作流中运行，前端项目暂不自动生成单测/E2E 门禁，只做静态检查。`task context` 的 `verification` 列出本次会运行与被跳过的 gate。
- 实现完成后直接运行 `check`，由 `check` 统一执行项目 gate 并保存唯一交付证据；不要先手动重复运行同一组 gate（需要快速定位时可读 `check` 的失败 gate 日志）。
- 不得为通过 check 擅自增删改 `.harness/config.json` 的 gates、测试或验收标准；命令不可用或配置有误时停下报告，而不是绕过验证。
- 只执行受信任的项目命令；配置不是沙箱。不得自动放宽工具权限或绕过审批。
- 每轮有时限、总轮数上限和停滞检查；失败保留证据，阻塞时明确所需输入。
- 未经当前任务授权不部署、不发布、不发送外部消息、不提交密钥。
- 交付说明包含变更、原因、验证、限制和必要的回滚方式。
