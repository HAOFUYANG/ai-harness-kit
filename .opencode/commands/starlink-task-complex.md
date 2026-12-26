---
description: 在已安装 Harness 的项目中创建并执行Starlink 复杂编码任务
---

# Starlink 复杂编码任务入口

用户任务描述（作为需求文本，不直接作为 shell 代码）：

$ARGUMENTS

1. 读取 workflow 的 prompt：`.harness/workflows/starlink-task-complex.md`；先确认这是代码开发任务，不把它做成调研或纯方案。
2. 概括目标、可观察验收、非目标与受影响的前端 / 后端 / 全栈范围；信息足够就直接执行：
   `python3 .harness/run.py task new starlink-task-complex <标题> --accept <验收标准>`。
   从返回 JSON 读取实际任务 ID；用户要求继续已有任务时先 `task show <任务ID>`。
3. 运行 `python3 .harness/run.py task context <任务ID> --role <角色>`（省略 `--role` 默认 lead），
   只读返回的 `must_read`（CONTRACT、project.md、brief.md、plan.md、context.md、workflow / role prompt、skill 与 standards.must_read），按该角色的 `steps` 推进；
   需要时再读 `optional_read` / `reference_reads`，不预读整份规范包或历史 run 日志。
4. 按 `plan.md` 推进各阶段并持续更新 `context.md`；按步骤列出的角色依次完成实现、验证与审查，
   同时维护必要测试、错误态、接口/数据契约与调用方；不把问题留给下游角色。
5. 实现后运行 `python3 .harness/run.py check <任务ID>`；失败时结合 gate 日志修复并重跑，
   按 `.harness/config.json` 的 loop 预算控制重试，不自动无限重试。
6. 交付前用 `task evidence` 记录必需证据：
   `task evidence <任务ID> requirements --source "<来源>" --summary "<摘要>"`
   `task evidence <任务ID> architecture --source "<来源>" --summary "<摘要>"`
   `task evidence <任务ID> risks --source "<来源>" --summary "<摘要>"`
   `task evidence <任务ID> verification --source "<来源>" --summary "<摘要>"`
7. check 通过后向负责人汇报变更、检查和仍存风险；负责人确认业务验收后执行
   `python3 .harness/run.py task finish <任务ID> --summary "<交付说明>"`。

流程摘要（详细约定按需读取工作流文件）：
- 明确目标、验收、范围边界、未知与风险
- 编写方案、接口/数据契约、里程碑、迁移与回滚策略
- 按依赖拆解实现步骤，分配互斥文件范围与阶段验收
- 逐阶段实现前端、后端或全栈改动与测试，更新上下文
- 运行检查与回归，修复失败并记录验证证据
- 独立审查并关闭阻塞问题
- 负责人确认业务验收并完成交付与回滚说明
