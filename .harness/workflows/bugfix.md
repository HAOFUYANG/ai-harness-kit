# Bug 修复

通用约束见 `.harness/CONTRACT.md`；本文件只列本 workflow 的步骤、上下文策略和交付要求。

建议角色：lead, backend, qa, reviewer

1. 记录环境、输入、预期与实际，建立最小复现
   - 参与角色：backend, qa
2. 定位根因并验证假设，确定影响范围
   - 参与角色：backend, lead
3. 实施最小修复，补充能防止复发的测试
   - 参与角色：backend
4. 执行复现与相关回归，审查相邻路径并交付
   - 参与角色：qa, reviewer, lead

交付物：复现与根因；修复与回归测试；验证记录与影响范围。

## 上下文策略

- 策略：evidence-first；检索范围：failure-chain
- 必读：环境、输入、预期与实际结果；最小复现步骤；失败日志的关键错误；相关调用链与最近改动；根因及验证证据；回归测试与相邻路径
- 默认暂缓：全仓架构调查；无关模块；全部历史日志
- finish 前需记录的 evidence key：reproduction, root_cause, regression
- 升级为 complex 的情况：影响多个模块；数据一致性或安全敏感；不可逆操作
- 标准包：enterprise-harness；`task context` 会按当前 workflow / role 返回 `standards.must_read`。
