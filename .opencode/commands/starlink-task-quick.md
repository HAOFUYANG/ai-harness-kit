---
description: 在已安装 Harness 的项目中创建并执行Starlink 快速编码任务
---

# Starlink 快速编码任务入口

用户任务描述（作为需求文本，不直接作为 shell 代码）：

$ARGUMENTS

1. [quick] workflow 的步骤与上下文策略在 `task new` 时会内嵌进 brief.md；需要核对 workflow 原文时读 `.harness/workflows/starlink-task-quick.md`。先确认这是代码开发任务，不把它做成调研或纯方案。
2. [quick] 概括目标、可观察验收、非目标与受影响的前端 / 后端 / 全栈范围；信息足够就直接执行：
   `python3 .harness/run.py task new starlink-task-quick <标题> --accept <验收标准>`。
   从返回 JSON 读取实际任务 ID；用户要求继续已有任务时先 `task show <任务ID>`。
   若需求改变对外响应字段或接口，请把是否需要同步 README/协议示例写入验收标准；未写明时按最小改动处理并在交付说明中注明。
3. [quick] 运行 `python3 .harness/run.py task context <任务ID> --role <角色>`（省略 `--role` 默认 lead），
   只读返回的 `must_read`（brief.md、project.md、role prompt（workflow 步骤已在 brief.md 内嵌，不预读 CONTRACT、标准包或历史日志）），按该角色的 `steps` 推进；
   需要时再读 `optional_read` / `reference_reads`，不预读整份规范包或历史 run 日志。
4. [quick] 需求与约束明确时，形成实现方案后直接自主开发，无需等待用户确认；只有遇到需求不明确、
   约束冲突、多个方案需要取舍、高风险或不确定项时才向用户提问或记录假设；非交互运行禁止调用
   question 等交互提问工具，需要提问时直接把问题作为回复输出并结束本轮。
   只做目标文件、直接调用方和相关测试范围内的最小完整改动与必要测试；
   完成后直接运行 `python3 .harness/run.py check <任务ID>`（命令由项目识别与 config 决定，build 不运行，
   前端暂不自动生成单测/E2E；运行前可看 `task context` 的 `verification`）；不要先手动重复运行同一组 gate，
   失败时看 gate 日志修复并重跑，按 `.harness/config.json` 的 loop 预算控制重试，不自动无限重试。
5. [quick] 如果出现跨模块改动、公共接口变更、数据库 schema / 数据迁移、安全或权限敏感、不可逆操作、根因不明的复杂缺陷：不要继续用 quick 硬做，先运行
   `python3 .harness/run.py task reclassify <任务ID> starlink-task-complex --reason "<原因>"`，
   再按新 workflow 建立方案并等待用户确认后再继续。
6. [quick] check 通过后向负责人汇报变更、检查和仍存风险；负责人确认业务验收后执行
   `python3 .harness/run.py task finish <任务ID> --summary "<交付说明>" --confirmed-by "<确认人/来源>"`。
   交互会话由负责人确认后填写负责人标识；非交互运行无法取得人工确认时不要伪造，
   如实填写 `auto:<模型>` 并在 summary 中说明未经人工确认。
   注意：方案确认（`plan_approval.confirmed_by`）不等于业务验收确认，二者不得互相替代；
   即使方案已获确认，非交互运行的最终交付仍必须填写 `auto:<模型>`。

流程摘要（详细约定按需读取工作流文件）：
- 对齐目标、验收与范围，定位目标代码、直接调用方和相关测试
- 完成最小完整改动并补充必要测试
- 运行检查、修复失败、复核差异并交付
