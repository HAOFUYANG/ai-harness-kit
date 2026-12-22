---
description: 在已安装 Harness 的项目中创建并执行Starlink 代码研发任务
argument-hint: <任务描述与验收要求>
---

# 星链代码研发任务入口

用户任务描述（作为需求文本，不直接作为 shell 代码）：

$ARGUMENTS

1. 读取 `.harness/CONTRACT.md` 和 `.harness/workflows/index.json` 中 `starlink-task` 的 prompt；
   内置流程是 `.harness/workflows/starlink-task.md`。先确认这是代码开发任务，不把它做成调研或纯方案。
2. 概括目标、可观察验收、非目标，以及前端 / 后端 / 全栈边界；信息足够就执行：
   `python3 .harness/run.py task new starlink-task <标题> --accept <验收标准>`。
   从返回 JSON 读取实际任务 ID。需要继续已有任务时先 `task show <任务ID>`。
3. 以开发工程师为主执行：
   `python3 .harness/run.py task context <任务ID> --role developer`。
   读返回的 `must_read`，其中必须包含 `.harness/skills/starlink-task/SKILL.md` 和 `.harness/roles/developer.md`。
   按 workflow 的步骤和 `roles` 推进：
   - lead + developer 对齐范围、验收和契约；
   - developer 读 skill，写 plan.md，确定文件范围与验证点；
   - developer 实现前端、后端或全栈改动及必要测试；
   - developer + qa 运行检查并修复；
   - reviewer 独立审查；
   - lead 确认业务验收并完成交付。
   角色不限于前端或后端；按改动面选择与项目技术栈匹配的标准和角色上下文。
   仅在任务有 `depends_on`、与旧任务在文件 / 接口 / tag 上重叠或属于重复故障时，
   先用 `python3 .harness/run.py task list` 找到相关任务，再读其 `delivery.md`、`context.md`
   和最近通过的 `check`；只读与当前验收有关的部分，不默认加载全部历史任务记录。
4. 接入 workflow skill：`starlink-task` 的 `skill-plan` 步骤通过 `uses` 声明了
   `skill:starlink-task`，对应文件是 `.harness/skills/starlink-task/SKILL.md`。
   先读它；宿主支持该 skill 且已获授权时按其方式使用，否则把它当文档手动遵循。
   `uses` 只是声明，不是自动调用；其他 skill / mcp / doc 引用同样先确认可用性和权限。
   无法使用时明确记录缺口，不要伪造调用结果。
5. 实现后运行 `python3 .harness/run.py check <任务ID>`；失败时看 gate 日志修复并重跑。
   按 `.harness/config.json` 的 loop 预算控制重试，不无限重试。
6. 交付前记录证据：
   `task evidence <任务ID> implementation --source "<文件或 diff 位置>" --summary "<改了什么>"`
   `task evidence <任务ID> verification --source "<check/测试记录>" --summary "<实际验证结果>"`
7. 本 workflow 要求独立审查：用
   `task delegate <任务ID> reviewer "独立审查 Starlink 任务" --scope "<只读审查范围>" --review-required`
   创建审查子任务；将审查写入 result.md / review.md 后 `task collect <任务ID> <子任务ID>`。
   主 Agent 复核审查发现，关闭阻塞问题。review / collect 后重新执行
   `python3 .harness/run.py check <任务ID>`，因为 delegate 会清除旧 last_check。
8. check 通过、证据和审查完成后向负责人汇报变更、验证、风险和未决问题；
   负责人确认业务验收后执行
   `python3 .harness/run.py task finish <任务ID> --summary "<交付说明>"`。

流程摘要（详细约定按需读取工作流文件）：
- 对齐目标、验收和前端 / 后端 / 全栈边界，定位目标代码与项目约定
- 读取 workflow skill 与适用规范，写实现方案和验证计划
- 实现前端、后端或全栈代码及必要测试
- 运行相关检查与测试，修复失败并复核差异
- 独立审查并关闭阻塞问题
- 负责人确认业务验收并完成交付
