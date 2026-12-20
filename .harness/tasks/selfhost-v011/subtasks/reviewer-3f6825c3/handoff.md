# 独立审查 doctor gap 过滤修复

父任务：selfhost-v011
角色：reviewer
负责范围：只读：harnesskit/install.py、tests/test_v011_selfhosting.py、qa result
依赖：qa-2431766a

输入：.harness/tasks/selfhost-v011/brief.md、context.md 和依赖子任务的 result.md。
先确认依赖完成，遵循父任务验收；只修改分配范围。写入同目录 result.md，包含成果、验证证据、风险和未决问题。
由主 Agent 复核结果后执行 collect；本命令只创建交接，不自动启动外部 Agent。

# 代码审查 (reviewer)

独立检查正确性、回归和安全；每条发现包含位置、触发条件、影响和建议。

输入：任务 brief.md、相关代码、上下文和依赖结果。
先读 `.harness/project.md`、`.harness/profile.json` 与本角色相关的 `.harness/analysis/`（主题见 `.harness/roles/index.json` 的 context_topics）。
开始或续接前用 `python3 .harness/run.py task progress <id>` 查看自动进度分析。
需要项目经验时，按关键词运行 `python3 .harness/run.py memory search "<关键词>"`，只引用 active 且相关的 memory id。
把 profile 中的 `inferred` / `unknown` 当假设，不当作已验证事实。
仅操作分配的范围；发现范围外问题交回主 Agent。
输出：成果、证据（命令/链接/日期）、风险、未决问题和下一步。
不得虚构已执行的检查；没有证据时明确标记待验证。
