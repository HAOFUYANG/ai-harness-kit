# 快速研发

通用约束见 `.harness/CONTRACT.md`；本文件只列本 workflow 的步骤、上下文策略和交付要求。

建议角色：lead, backend, qa

1. 阅读相关实现和项目约定，明确最小验收
   - 参与角色：lead, backend
2. 实现最小完整改动
   - 参与角色：backend
3. 执行相关检查，复核差异并交付
   - 参与角色：backend, qa, lead

交付物：实现与必要测试；验证记录；交付说明。

## 上下文策略

- 策略：minimal-just-in-time；检索范围：targeted
- 必读：验收标准原文；目标文件与直接调用方；最近的相关测试；目标文件附近的局部约定
- 默认暂缓：全量项目分析；整份标准包；历史 run 日志
- finish 前需记录的 evidence key：无
- 升级为 complex 的情况：跨模块改动；公共接口变更；数据库 schema / 数据迁移；安全或权限敏感；不可逆操作
- 标准包：enterprise-harness；`task context` 会按当前 workflow / role 返回 `standards.must_read`。
