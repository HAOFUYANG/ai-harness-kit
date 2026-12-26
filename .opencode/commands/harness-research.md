---
description: 在已安装 Harness 的项目中创建并执行产品调研任务
---

# 产品调研任务入口

用户任务描述（作为需求文本，不直接作为 shell 代码）：

$ARGUMENTS

1. [research] 定位当前项目根目录，读取 workflow 的 prompt：`.harness/workflows/research.md`
   （自定义 workflow 读取 `.harness/custom/workflows/research.json`）；
   同时按该 workflow 的 `context_policy` 开始。不要先全量加载历史日志。
   如果没有安装 Harness，说明需先 init，不自行修改全局配置。
2. [research] 根据用户描述确定目标和可观察的验收；有足够信息就直接执行，缺少任务目标时询问目标。
   从项目根目录调用 `python3 .harness/run.py task new research <标题> --accept <验收标准>`。
   使用真实参数安全传递用户文本，避免把需求中的反引号、美元符号或换行当作 shell 代码。
   不指定 `--id` 时按当前 Git 分支生成 `<分支>/<序号>-<UTC时间>-<标题简称>` 的任务 ID
   （无 Git 或 detached HEAD 用 `default`）；也可以显式使用 `--id <短名称>`（位于任务根目录）。
   从返回 JSON 读取实际任务 ID。
   创建后运行 `python3 .harness/run.py task context <任务ID> --role <角色>`（省略 `--role` 时默认 lead），
   按返回的 must_read 与 steps 读取，而不是一次读完所有标准。
   用户明确要求继续已有任务时先 task show 对应 ID，按该任务实际工作流续接，避免重复创建。
3. [research] 立即执行工作流，不能停在创建资料。角色按需读取；复杂任务维护计划并持续更新 context.md，
   多角色按 steps 顺序推进，需要并行时自行保证文件所有权互斥。
4. [research] 在当前会话中完成 Observe → Plan → Act → Verify → Review，持续更新上下文和证据。
   实现阶段结束运行 `python3 .harness/run.py check <任务ID>`。
   检查失败时结合日志修复重试，读取 config.json 的 loop 配置中 max_rounds、timeout_seconds 和
   stagnation_rounds 作为本会话推进预算；没有门禁时说明待配置，不能宣称通过。
   本入口是 Agent 指令，不是后台调度器；需要可强制执行的超时/轮数时由用户运行 harness loop。
5. [research] 交付前按 `required_evidence` 用 `task evidence <id> <key> --source <...> --summary <...>`
   记录证据。信息不足或出现升级条件时，暂停并按 context_policy 处理。
   交付时提供任务 ID、变更/调研结论、检查证据、风险和未决问题。
   checks_passed 后仍需负责人确认业务验收再 task finish，不擅自将机械检查通过视为已交付。

流程摘要（详细约定按需读取工作流文件）：
- 明确决策问题、目标用户、时间范围与比较维度
- 检索一手资料，记录来源链接、采集日期和适用范围
- 区分事实、推断与未知，比较成本、收益和风险
- 提供建议、替代方案、验证实验和决策条件
