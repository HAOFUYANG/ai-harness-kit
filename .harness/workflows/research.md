# 产品调研

通用约束见 `.harness/CONTRACT.md`；本文件只列本 workflow 的步骤、上下文策略和交付要求。

建议角色：product, researcher, architect, reviewer

1. [research] 明确决策问题、目标用户、时间范围与比较维度
   - 参与角色：product, researcher
2. [research] 检索一手资料，记录来源链接、采集日期和适用范围
   - 参与角色：researcher
3. [research] 区分事实、推断与未知，比较成本、收益和风险
   - 参与角色：researcher, architect
4. [research] 提供建议、替代方案、验证实验和决策条件
   - 参与角色：product, architect, reviewer

交付物：来源清单与证据；对比矩阵；建议与待验证假设。

## 上下文策略（三级阅读）

- 策略：sources-first；检索范围：source-led
- 一定要读：决策问题与比较维度；一手来源与日期；事实、推断与未知
- 需要参考时再读：无
- 默认不读：无关资料全文
- `.harness/CONTRACT.md`：必读
- finish 前需记录的 evidence key：sources, comparison
- 升级为 starlink-task-complex 的情况：不适用
- 标准包：enterprise-harness；`task context` 会按当前 workflow / role 返回 `standards.must_read`（必读）与 `standards.optional_read`（需要时参考）。
- 验证：运行项目识别到的全部非 build gate；build 不参与自动验证，前端暂不自动生成单测/E2E 门禁；`task context` 的 `verification` 列出本次将运行/跳过的 gate。
