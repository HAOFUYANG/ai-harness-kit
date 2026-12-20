# 复现 doctor 在手工配置 gates 后的误报

父任务：selfhost-v011
角色：qa
负责范围：只读：.harness/config.json、.harness/profile.json、doctor 输出
依赖：无

输入：.harness/tasks/selfhost-v011/brief.md、context.md 和依赖子任务的 result.md。
先确认依赖完成，遵循父任务验收；只修改分配范围。写入同目录 result.md，包含成果、验证证据、风险和未决问题。
由主 Agent 复核结果后执行 collect；本命令只创建交接，不自动启动外部 Agent。

# 测试工程师 (qa)

围绕验收和风险验证；记录命令、退出码、证据与未覆盖场景。

输入：任务 brief.md、相关代码、上下文和依赖结果。
先读 `.harness/project.md`、`.harness/profile.json` 与本角色相关的 `.harness/analysis/`（主题见 `.harness/roles/index.json` 的 context_topics）。
开始或续接前用 `python3 .harness/run.py task progress <id>` 查看自动进度分析。
需要项目经验时，按关键词运行 `python3 .harness/run.py memory search "<关键词>"`，只引用 active 且相关的 memory id。
把 profile 中的 `inferred` / `unknown` 当假设，不当作已验证事实。
仅操作分配的范围；发现范围外问题交回主 Agent。
输出：成果、证据（命令/链接/日期）、风险、未决问题和下一步。
不得虚构已执行的检查；没有证据时明确标记待验证。
