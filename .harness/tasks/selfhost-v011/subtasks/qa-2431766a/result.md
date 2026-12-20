# QA 复现：doctor 在手工配置 gates 后仍误报

## 复现
- `.harness/config.json` 的 gates 已经是：unit-tests / byte-compile / cli-help。
- 但 `python3 .harness/run.py doctor` 仍输出：
  - 未发现可用的候选质量门禁；check/loop/finish 无法通过。
  - 未发现 test 脚本或可确认的测试命令；不要宣称已有自动化测试。

## 根因
- `harnesskit/analysis.py:358-363` 在 build_analysis 时只检查从项目脚本解析出的候选 gates，不知道手动写入的 `.harness/config.json`。
- `harnesskit/install.py:404-408` 的 doctor 会把 profile.gaps 的所有 warning 文案直接追加，不判断 config.gates 是否已经满足。
- 这个 Python 仓库没有 package.json test 脚本，所以分析里永远是 no-gates + missing-test。

## 建议验收
1. config.gates 非空时，no-gates 的 warning 不再出现在 doctor.warnings。
2. config.gates 中存在测试 gate（name/argv 识别）时，missing-test 不再出现。
3. 没有 gates 或只有非测试 gate 时，仍保留应保留的 warning。
4. 增加回归测试。
