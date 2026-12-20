# 自举验证：手动配置 gates 后 doctor 仍误报无门禁/无测试

任务类型：bugfix

## 目标与范围

自举验证：手动配置 gates 后 doctor 仍误报无门禁/无测试

## 验收标准

- config.gates 非空时，doctor 不再出现‘未发现可用的候选质量门禁；check/loop/finish 无法通过’警告
- 配置中有明确测试 gate（名称或 argv 含 test/unittest/pytest）时，doctor 不再出现 missing-test 警告
- 没有配置 gates，或只有非测试 gate 时，原有警告仍保留
- 新增回归测试覆盖上述正反情况，完整 unittest 通过
- self repo 的 .harness gates（unit-tests / byte-compile / cli-help）全部通过

验收标准的当前权威记录在 task.json.acceptance；后续 task accept 会更新该记录。

## 约束与非目标

按项目现有约定实现，补充影响范围和依赖。

# Bug 修复

建议角色：lead, backend, qa, reviewer

1. 记录环境、输入、预期与实际，建立最小复现
2. 定位根因并验证假设，确定影响范围
3. 实施最小修复，补充能防止复发的测试
4. 执行复现与相关回归，审查相邻路径并交付

交付物：复现与根因；修复与回归测试；验证记录与影响范围。
每一步必须有可追溯证据；失败回到相关步骤，范围变化更新 brief 和 plan。
