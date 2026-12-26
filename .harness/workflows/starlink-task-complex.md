# Starlink 复杂编码

通用约束见 `.harness/CONTRACT.md`；本文件只列本 workflow 的步骤、上下文策略和交付要求。

建议角色：product, architect, lead, frontend, backend, developer, qa, reviewer, devops

1. [complex] 明确目标、验收、范围边界、未知与风险 — 核对现有行为与接口边界，列出未知、风险和非目标；不把方案设计留到实现阶段补。
   - 参与角色：product, lead, architect
2. [complex] 编写方案、接口/数据契约、里程碑、迁移与回滚策略 — 读取适用规范，在 plan.md 写清步骤、文件所有权、契约、里程碑、风险、迁移与回滚策略。
   - 参与角色：architect, lead, devops
3. [complex] 按依赖拆解实现步骤，分配互斥文件范围与阶段验收 — 在 plan.md 中写明实现顺序、依赖、文件所有权和每阶段验收；不要跳过计划直接实现。
   - 参与角色：lead
4. [complex] 向用户提交开发方案与计划，等待用户明确确认 — 进入实现前向用户展示 plan.md 的目标、范围、接口/数据契约、步骤、文件所有权、风险与回滚并请求明确确认；用户确认前不得开始开发，也不得自行记录确认。非交互运行禁止调用 question 工具，直接把方案与确认请求作为回复输出并结束本轮；无法取得确认时停在方案阶段并报告等待确认。确认后用 task approve-plan 记录，方案变更需重新确认。
   - 参与角色：lead, product
5. [complex] 逐阶段实现前端、后端或全栈改动与测试，更新上下文 — 仅在 plan.md 已获用户确认（task approve-plan 有效）后按 plan.md 实现，接口、数据、组件、调用方与必要测试（含错误态）一起维护，持续更新 context.md。
   - 参与角色：frontend, backend, developer, lead
6. [complex] 运行检查与回归，修复失败并记录验证证据 — 直接运行 check 由 Harness 统一执行项目 gate 并保存证据，不要先手动重复运行同一组 gate；记录实际命令与结果，失败回到实现修复，不得跳过检查后宣称通过。
   - 参与角色：developer, qa, lead
7. [complex] 独立审查并关闭阻塞问题 — 检查正确性、回归、安全与验收证据，把审查结论写入 context.md 或交付说明并关闭阻塞问题。
   - 参与角色：reviewer
8. [complex] 负责人确认业务验收并完成交付与回滚说明 — 核对验收均有实现或测试证据、残余风险与回滚方式，确认最近一次 check 仍有效后执行 finish。
   - 参与角色：lead, devops

交付物：架构决策与执行计划；前端 / 后端 / 全栈实现与必要测试；验证与审查证据；迁移及回滚说明。

## 上下文策略（三级阅读）

- 策略：survey-then-decide；检索范围：broad-then-targeted
- 一定要读：`.harness/CONTRACT.md` 通用工程契约；需求边界与验收原文；`plan.md` 的步骤、接口/数据契约、依赖与文件所有权、风险与回滚；`standards.must_read` 中当前角色必须遵循的标准；当前角色参与的 `steps` 与 role prompt（workflow 步骤已内嵌在 brief.md）
- 需要参考时再读：`.harness/profile.json`（技术栈与脚本事实）；`.harness/config.json`（门禁与 loop 预算）；`context.md` / `progress.json` / handoffs（续接或换人时）；`standards.optional_read` 中未列必读的规范（按场景）；相关历史任务的 delivery / context / 通过的 check（仅在依赖、重叠或重复故障时）
- 默认不读：原始 run 日志（排障时只读失败 gate 尾部）；无关历史任务与无关模块；整份规范包全文；与当前角色无关的 workflow / role prompt
- `.harness/CONTRACT.md`：必读
- finish 前需记录的 evidence key：requirements, architecture, risks, verification
- 升级为 starlink-task-complex 的情况：不适用
- 标准包：enterprise-harness；`task context` 会按当前 workflow / role 返回 `standards.must_read`（必读）与 `standards.optional_read`（需要时参考）。
- 验证：运行项目识别到的全部非 build gate；build 不参与自动验证，前端暂不自动生成单测/E2E 门禁；`task context` 的 `verification` 列出本次将运行/跳过的 gate。
- 方案确认：实现前必须完成 `plan.md` 并获得用户明确确认；确认后运行 `python3 .harness/run.py task approve-plan <id> --confirmed-by <确认人/来源>`；未确认或方案变更后不得开始实现/通过 check（非交互运行禁止调用 question 工具，直接把方案与确认请求作为回复输出并结束本轮）。
