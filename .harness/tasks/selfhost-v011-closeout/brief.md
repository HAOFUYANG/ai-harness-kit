# 自举验证收尾：文档定稿后再次通过三 gates

任务类型：quick

## 目标与范围

自举验证收尾：文档定稿后再次通过三 gates

## 验收标准

- 文档定稿后运行 analyze --refresh，analysis.stale=false 且 doctor 仅保留真实 TRAE 提醒
- self repo 的 unit-tests / byte-compile / cli-help 三个 gates 全部 passed=true
- 完成记录写入任务并 task finish，check_is_current=true

验收标准的当前权威记录在 task.json.acceptance；后续 task accept 会更新该记录。

## 约束与非目标

按项目现有约定实现，补充影响范围和依赖。

# 快速研发

建议角色：lead, backend, qa

1. 阅读相关实现和项目约定，明确最小验收
2. 实现最小完整改动
3. 执行相关检查，复核差异并交付

交付物：实现与必要测试；验证记录；交付说明。
每一步必须有可追溯证据；失败回到相关步骤，范围变化更新 brief 和 plan。
