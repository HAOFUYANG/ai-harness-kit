# 快速研发

建议角色：lead, backend, qa

1. 阅读相关实现和项目约定，明确最小验收
2. 实现最小完整改动
3. 执行相关检查，复核差异并交付

交付物：实现与必要测试；验证记录；交付说明。

## 上下文策略

- 策略：minimal-just-in-time；检索范围：targeted
- 必读：验收标准原文；目标文件与直接调用方；最近的相关测试；目标文件附近的局部约定
- 默认暂缓：全量项目分析；整份标准包；历史 run 日志
- finish 前需记录的 evidence key：无
- 升级为 complex 的情况：跨模块改动；公共接口变更；数据库 schema / 数据迁移；安全或权限敏感；不可逆操作
- 先用 `task context <id> --role <role>` 查看当前上下文；信息不足时继续读原文，不要把摘要当事实或用假设填空。
- 标准包：enterprise-harness；`task context` 会按当前 workflow / role 返回 `standards.must_read`。
每一步必须有可追溯证据；失败回到相关步骤，范围变化更新 brief 和 plan。
