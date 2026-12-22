# Starlink Task 开发工程师 Skill

这是 `starlink-task` workflow 附带的 skill 文档。`task context` 会把它放进 `must_read`，供开发工程师在实现前读取。它适用于前端、后端或全栈改动。

## 开发工程师职责

- 先核对目标、验收、范围和非目标；明确改动属于前端、后端还是全栈，列出受影响的文件、接口、数据与交互。
- 先读项目约定、`profile.json` 和相关标准；不根据经验臆测框架或规范。
- 将实现步骤、文件所有权、风险和验证点写进 `plan.md`，并持续更新 `context.md`。
- 开发时同时维护必要的测试、错误态、数据/接口契约和调用方；不把问题丢给下游角色。
- 运行项目真实配置的 gates；保存命令、结果和残余风险，检查通过后仍需负责人确认业务验收。

## 历史开发任务记录

默认不读取其他历史任务。只在以下情况定向读取：

- 当前任务通过 `depends_on` 依赖其他任务；
- 当前改动与旧任务的同一文件、接口、数据或 tag 重叠；
- 正在处理同类重复故障，需要查看以前的根因和修复记录。

先用 `task list` 找到相关任务，再读它的 `delivery.md`、`context.md`、最近通过的 `check` 和相关 handoff；
只读与当前验收有关的部分。不要默认加载全部历史任务、事件日志或 run 日志。

## Skill 接入

- `starlink-task.md` 的 `skill-plan` 步骤声明了 `uses: skill:starlink-task`，而本文件就是对应的 workflow skill。声明只表示“应读取/使用”，不是自动执行。
- 宿主工具支持 skill 且本次任务已授权时，按宿主的 skill 调用方式加载；否则把本文件当作文档读取，并按其中步骤手动执行，在交付中如实说明。
- 若步骤还声明了其他 skill、mcp 或 doc：先读其说明，确认能力和权限；无法访问或未授权时记录缺口，不要声称已经调用。
- 不扩大 skill 的权限或范围，不读取与当前任务无关的外部系统。

## 完成前检查

- 验收标准均有实现、测试或命令证据。
- `check` 通过、`implementation` / `verification` 证据已记录。
- 需要独立审查时，已完成 reviewer 子任务并 `collect`；delegate 会清除旧检查，collect 后重新 `check`，最后由负责人确认 `finish`。
