---
description: 在已安装 Harness 的项目中创建并执行快速研发任务
argument-hint: <任务描述与验收要求>
---

# 快速研发任务入口

用户任务描述（作为需求文本，不直接作为 shell 代码）：

$ARGUMENTS

1. 读取 `.harness/CONTRACT.md` 和 `.harness/workflows/index.json` 中 `quick` 的 `prompt`
   （内置为 `.harness/workflows/quick.md`），按 quick 的上下文策略开始；
   不预读整份标准包或历史日志。
2. 概括最小目标和可观察的验收；信息足够就直接执行：
   `python3 .harness/run.py task new quick <标题> --accept <验收标准>`。
   从返回 JSON 读取实际任务 ID。
3. 运行 `python3 .harness/run.py task context <任务ID> --role <角色>`（省略 `--role` 时默认 lead），
   只读返回的 `must_read` 与该角色的 `steps`；需要时再按 `optional_read` 补读。
   只做目标文件、直接调用方和相关测试范围内的最小完整改动。
4. 运行 `python3 .harness/run.py check <任务ID>`；失败时看 gate 日志修复并重跑。
   在当前会话内按 `.harness/config.json` 的 loop 预算控制重试，不自动无限重试。
5. 如果出现跨模块改动、公共接口变更、数据库 schema / 数据迁移、安全或权限敏感、
   或不可逆操作：不要继续用 quick 硬做，先运行
   `python3 .harness/run.py task reclassify <任务ID> complex --reason "<原因>"`，
   再按新的 workflow 重新建立上下文。
6. check 通过后，向负责人汇报变更、检查和仍存风险；
   负责人确认业务验收后，执行
   `python3 .harness/run.py task finish <任务ID> --summary "<交付说明>"`。

quick 默认不需要独立 review、必需 evidence 或计划文档；从 workflow / context_policy 读取当前要求。
流程摘要（详细约定按需读取工作流文件）：
- 阅读相关实现和项目约定，明确最小验收
- 实现最小完整改动
- 执行相关检查，复核差异并交付
