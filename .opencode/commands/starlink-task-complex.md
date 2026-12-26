---
description: 在已安装 Harness 的项目中创建并执行Starlink 复杂编码任务
---

# Starlink 复杂编码任务入口

用户任务描述（作为需求文本，不直接作为 shell 代码）：

$ARGUMENTS

1. [complex] workflow 的步骤与上下文策略在 `task new` 时会内嵌进 brief.md；需要核对 workflow 原文时读 `.harness/workflows/starlink-task-complex.md`。先确认这是代码开发任务，不把它做成调研或纯方案。
2. [complex] 概括目标、可观察验收、非目标与受影响的前端 / 后端 / 全栈范围；信息足够就直接执行：
   `python3 .harness/run.py task new starlink-task-complex <标题> --accept <验收标准>`。
   从返回 JSON 读取实际任务 ID；用户要求继续已有任务时先 `task show <任务ID>`。
   若需求改变对外响应字段或接口，请把是否需要同步 README/协议示例写入验收标准；未写明时按最小改动处理并在交付说明中注明。
3. [complex] 运行 `python3 .harness/run.py task context <任务ID> --role <角色>`（省略 `--role` 默认 lead），
   只读返回的 `must_read`（CONTRACT、project.md、brief.md、plan.md、context.md、role prompt 与 standards.must_read），按该角色的 `steps` 推进；
   需要时再读 `optional_read` / `reference_reads`，不预读整份规范包或历史 run 日志。
4. [complex] 先只完成 requirements / architecture / plan-split：把开发方案写入 `plan.md`
   （目标与范围、接口/数据契约、文件所有权、实现步骤、验证方式、风险与回滚）。
   在开始实现前向用户展示方案并请求明确确认；用户未明确确认前不得进入实现，
   也不得自行调用 `approve-plan` 或伪造确认；非交互运行禁止调用 question 等交互提问工具，
   直接把方案与确认请求作为回复输出并结束本轮，无法取得确认时停在方案阶段并报告等待确认。
5. [complex] 用户明确确认后运行 `python3 .harness/run.py task approve-plan <任务ID> --confirmed-by "<确认人/来源>"`
   （可附 `--summary "<确认结论>"`）记录方案确认；若之后修改 `plan.md`，原确认失效，需重新请求用户确认。
6. [complex] 确认有效后按 `plan.md` 推进各阶段并持续更新 `context.md`；按步骤列出的角色依次完成实现、验证与审查，
   同时维护必要测试、错误态、接口/数据契约与调用方；不把问题留给下游角色。
7. [complex] 实现后直接运行 `python3 .harness/run.py check <任务ID>`（命令由项目识别与 config 决定，build 不运行，
   前端暂不自动生成单测/E2E；运行前可看 `task context` 的 `verification`）；不要先手动重复运行同一组 gate，
   失败时结合 gate 日志修复并重跑，按 `.harness/config.json` 的 loop 预算控制重试，不自动无限重试。
8. [complex] 交付前用 `task evidence` 记录必需证据：
   `task evidence <任务ID> requirements --source "<来源>" --summary "<摘要>"`
   `task evidence <任务ID> architecture --source "<来源>" --summary "<摘要>"`
   `task evidence <任务ID> risks --source "<来源>" --summary "<摘要>"`
   `task evidence <任务ID> verification --source "<来源>" --summary "<摘要>"`
9. [complex] check 通过后向负责人汇报变更、检查和仍存风险；负责人确认业务验收后执行
   `python3 .harness/run.py task finish <任务ID> --summary "<交付说明>" --confirmed-by "<确认人/来源>"`。
   交互会话由负责人确认后填写负责人标识；非交互运行无法取得人工确认时不要伪造，
   如实填写 `auto:<模型>` 并在 summary 中说明未经人工确认。
   注意：方案确认（`plan_approval.confirmed_by`）不等于业务验收确认，二者不得互相替代；
   即使方案已获确认，非交互运行的最终交付仍必须填写 `auto:<模型>`。

流程摘要（详细约定按需读取工作流文件）：
- 明确目标、验收、范围边界、未知与风险
- 编写方案、接口/数据契约、里程碑、迁移与回滚策略
- 按依赖拆解实现步骤，分配互斥文件范围与阶段验收
- 向用户提交开发方案与计划，等待用户明确确认
- 逐阶段实现前端、后端或全栈改动与测试，更新上下文
- 运行检查与回归，修复失败并记录验证证据
- 独立审查并关闭阻塞问题
- 负责人确认业务验收并完成交付与回滚说明
