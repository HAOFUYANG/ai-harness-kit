# 复杂场景

建议角色：product, architect, lead, frontend, backend, qa, reviewer, devops

1. 调查系统边界和需求，列出未知与风险
2. 编写方案、接口契约、里程碑和回滚策略
3. 按依赖拆解子任务，分配互斥文件范围
4. 逐阶段实现、验证和集成，更新上下文
5. 独立审查并关闭阻塞问题，准备交付和回滚

交付物：架构决策与执行计划；子任务交接与实现；回归和审查证据；迁移及回滚说明。

## 上下文策略

- 策略：survey-then-decide；检索范围：broad-then-targeted
- 必读：需求边界与验收原文；架构与接口/数据契约；依赖与文件所有权；风险、迁移与回滚；相关标准条目与项目既有约定
- 默认暂缓：原始任务日志（按需定位）
- finish 前需记录的 evidence key：requirements, architecture, risks
- 升级为 complex 的情况：不适用
- 先用 `task context <id> --role <role>` 查看当前上下文；信息不足时继续读原文，不要把摘要当事实或用假设填空。
- 标准包：enterprise-harness；`task context` 会按当前 workflow / role 返回 `standards.must_read`。
每一步必须有可追溯证据；失败回到相关步骤，范围变化更新 brief 和 plan。
