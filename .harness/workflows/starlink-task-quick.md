# Starlink 快速编码

通用约束见 `.harness/CONTRACT.md`；本文件只列本 workflow 的步骤、上下文策略和交付要求。

建议角色：lead, developer, qa

1. [quick] 对齐目标、验收与范围，定位目标代码、直接调用方和相关测试 — 核对目标、验收与非目标；信息不足、存在取舍或约束冲突时向用户提问；信息足够时形成实现方案后可直接自主开发，无需等待用户确认。只在有 depends_on、文件/接口重叠或重复故障时再查相关历史任务。
   - 参与角色：lead, developer
2. [quick] 完成最小完整改动并补充必要测试 — 按项目既有约定实现最小完整改动，同时维护必要测试与调用方；不做范围外重构。
   - 参与角色：lead, developer
3. [quick] 运行检查、修复失败、复核差异并交付 — 运行项目真实配置的检查，失败则修复重跑；复核差异并记录残余风险，由负责人确认验收。
   - 参与角色：lead, developer, qa

交付物：最小完整改动与必要测试；验证记录；交付说明。

## 上下文策略（三级阅读）

- 策略：minimal-just-in-time；检索范围：targeted
- 一定要读：验收标准原文；目标文件、直接调用方与相关测试；`.harness/project.md` 的项目约定；brief.md 内嵌的 workflow 步骤与当前角色 prompt
- 需要参考时再读：`.harness/CONTRACT.md`（通用工程契约）；`.harness/config.json`（门禁与 loop 预算）；`.harness/profile.json`（技术栈与脚本事实）；当前任务的 `context.md`（续接与记录发现时）；企业规范索引 `.harness/standards/enterprise-harness/design-rules/README.md`（需要核对团队规范时）；相关历史任务的 delivery / context / 通过的 check（仅在依赖、重叠或重复故障时）
- 默认不读：企业标准包正文；全量项目分析；无关历史任务与历史 run 日志；roles / workflows 索引与各目录 README
- `.harness/CONTRACT.md`：需要时参考
- finish 前需记录的 evidence key：无
- 升级为 starlink-task-complex 的情况：跨模块改动；公共接口变更；数据库 schema / 数据迁移；安全或权限敏感；不可逆操作；根因不明的复杂缺陷
- 标准包：无（不自动注入规范文档；需要核对团队规范时查阅 `.harness/standards/` 索引）。
- 验证：运行项目识别到的全部非 build gate；build 不参与自动验证，前端暂不自动生成单测/E2E 门禁；`task context` 的 `verification` 列出本次将运行/跳过的 gate。
