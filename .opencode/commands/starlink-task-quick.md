---
description: 在已安装 Harness 的项目中创建并执行Starlink 快速编码任务
---

# Starlink 快速编码任务入口

用户任务描述（作为需求文本，不直接作为 shell 代码）：

$ARGUMENTS

1. 读取 workflow 的 prompt：`.harness/workflows/starlink-task-quick.md`；先确认这是代码开发任务，不把它做成调研或纯方案。
2. 概括目标、可观察验收、非目标与受影响的前端 / 后端 / 全栈范围；信息足够就直接执行：
   `python3 .harness/run.py task new starlink-task-quick <标题> --accept <验收标准>`。
   从返回 JSON 读取实际任务 ID；用户要求继续已有任务时先 `task show <任务ID>`。
3. 运行 `python3 .harness/run.py task context <任务ID> --role <角色>`（省略 `--role` 默认 lead），
   只读返回的 `must_read`（brief.md、project.md、workflow / role prompt，不预读 CONTRACT、标准包或历史日志），按该角色的 `steps` 推进；
   需要时再读 `optional_read` / `reference_reads`，不预读整份规范包或历史 run 日志。
4. 只做目标文件、直接调用方和相关测试范围内的最小完整改动与必要测试；
   然后运行 `python3 .harness/run.py check <任务ID>`，失败时看 gate 日志修复并重跑，
   按 `.harness/config.json` 的 loop 预算控制重试，不自动无限重试。
5. 如果出现跨模块改动、公共接口变更、数据库 schema / 数据迁移、安全或权限敏感、不可逆操作、根因不明的复杂缺陷：不要继续用 quick 硬做，先运行
   `python3 .harness/run.py task reclassify <任务ID> starlink-task-complex --reason "<原因>"`，
   再按新 workflow 重新建立上下文。
6. check 通过后向负责人汇报变更、检查和仍存风险；负责人确认业务验收后执行
   `python3 .harness/run.py task finish <任务ID> --summary "<交付说明>"`。

流程摘要（详细约定按需读取工作流文件）：
- 对齐目标、验收与范围，定位目标代码、直接调用方和相关测试
- 完成最小完整改动并补充必要测试
- 运行检查、修复失败、复核差异并交付
