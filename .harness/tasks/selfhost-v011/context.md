# 续接上下文

- 自举对象：`starlink-harness/.harness`，升级前是 v0.3.1，现为 v0.11.0；`status.drift=[]`。
- 配置 gates 不属于 analysis.gaps 的来源：analysis 只看 package.json 候选，Python 仓库候选为空。
- 因此 doctor 需要能识别 config.gates 已配置（no-gates 消失），并能从 gate name/argv 识别 test（missing-test 消失）。
- 修复：`harnesskit/install.py` 的 `_has_test_gate` + doctor 过滤两条 gap 文案；新增 `tests/test_v011_selfhosting.py`。
- 当前状态：qa 已复现并 collect；待 reviewer、check、finish。
