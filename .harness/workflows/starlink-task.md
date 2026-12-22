# Starlink 代码研发

通用约束见 `.harness/CONTRACT.md`；本文件只列本 workflow 的步骤、上下文策略和交付要求。

建议角色：lead, developer, qa, reviewer

1. 对齐目标、验收和前端 / 后端 / 全栈边界，定位目标代码与项目约定 — 开发工程师核对现有行为、接口或交互契约；范围不明的先记录并确认。只有任务有 depends_on、与旧任务在文件/接口/tag 上重叠或属于重复故障时，才用 task list 找相关历史任务，读其 delivery.md、context.md 与最近通过检查；其他历史不默认读取。
   - 参与角色：lead, developer
2. 读取 workflow skill 与适用规范，写实现方案和验证计划 — 读取 `.harness/skills/starlink-task/SKILL.md`；按需读前端/后端标准，在 plan.md 写清步骤、文件范围、契约和验证点。
   - 建议引用（声明，不是自动执行）：skill:starlink-task
   - 参与角色：developer
3. 实现前端、后端或全栈代码及必要测试 — 按确认的方案与 skill 实现，接口、数据、组件与调用方一起维护。
   - 参与角色：developer
4. 运行相关检查与测试，修复失败并复核差异 — 记录实际命令和结果；失败回到实现，不得跳过检查后宣称通过。
   - 参与角色：developer, qa
5. 独立审查并关闭阻塞问题 — 检查正确性、回归、安全和验收证据，留下审查结论。
   - 参与角色：reviewer
6. 负责人确认业务验收并完成交付 — 审查 collect 后重新 check（delegate 会清除旧 last_check），核对证据、风险和未决问题后执行 finish。
   - 参与角色：lead

交付物：前端 / 后端 / 全栈实现与必要测试；实现与验证证据；审查结论与残余风险；交付说明。

## 上下文策略

- 策略：engineering-first；检索范围：targeted
- 必读：验收标准原文；目标代码、直接调用方与相关测试；项目约定与适用 skill；接口、数据或交互契约（按改动面）；适用的标准条目；相关历史任务的交付与验证证据（仅在依赖、文件/接口重叠或重复故障时）
- 默认暂缓：无关模块；整份标准包；无关历史任务；历史 run 日志（仅排障或审计时）
- finish 前需记录的 evidence key：implementation, verification
- 升级为 complex 的情况：不适用
- 标准包：enterprise-harness；`task context` 会按当前 workflow / role 返回 `standards.must_read`。
本工作流在交付前需要独立审查并留下 review.md。

## 工作流 Skill

- `.harness/skills/starlink-task/SKILL.md`
先读这些文档。`uses` 只是声明，不是自动执行；具体权限仍由宿主确认。
