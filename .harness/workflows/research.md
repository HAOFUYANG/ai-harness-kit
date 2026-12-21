# 产品调研

建议角色：product, researcher, architect, reviewer

1. 明确决策问题、目标用户、时间范围与比较维度
2. 检索一手资料，记录来源链接、采集日期和适用范围
3. 区分事实、推断与未知，比较成本、收益和风险
4. 提供建议、替代方案、验证实验和决策条件

交付物：来源清单与证据；对比矩阵；建议与待验证假设。

## 上下文策略

- 策略：sources-first；检索范围：source-led
- 必读：决策问题与比较维度；一手来源与日期；事实、推断与未知
- 默认暂缓：无关资料全文
- finish 前需记录的 evidence key：sources, comparison
- 升级为 complex 的情况：不适用
- 先用 `task context <id> --role <role>` 查看当前上下文；信息不足时继续读原文，不要把摘要当事实或用假设填空。
- 标准包：enterprise-harness；`task context` 会按当前 workflow / role 返回 `standards.must_read`。
每一步必须有可追溯证据；失败回到相关步骤，范围变化更新 brief 和 plan。
