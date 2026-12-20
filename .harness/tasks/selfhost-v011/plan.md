# 执行计划

1. 自举：用 `python3 harness.py --project . upgrade` 将 `.harness` 从 0.3.1 升到 0.11.0。
2. 配置 gates：`unit-tests`（python3.11 unittest）、`byte-compile`、`cli-help`。
3. 用该仓库的 `bugfix` 工作流建任务 `selfhost-v011`，通过 `task delegate` 让 qa 复现误报。
4. 修复 doctor：profile.gaps 的 no-gates / missing-test 在 config.gates 已满足时不再提示。
5. 新增回归测试，运行全量 unittest；通过 `.harness/run.py check selfhost-v011` 验证。
6. 写自举验证记录，人工验收后 finish —— 所有步骤由本仓库自己的 Harness 管理。
