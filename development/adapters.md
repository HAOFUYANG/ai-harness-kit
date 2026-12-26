# 工具适配依据

当前版本仅支持 **OpenCode** 适配：入口是 `AGENTS.md` 受管块与 `.opencode/commands/*.md`，角色定义在 `.harness/roles/*.md`。
Claude Code、Codex、TRAE 的入口、技能、Agent 与规则适配已移除；升级时会清理旧版未修改的受管文件，并剥离 `CLAUDE.md` 的受管块（保留用户自有文本）。

## OpenCode

- [Rules](https://opencode.ai/docs/rules/)：项目级 `AGENTS.md` 导航到 `.harness/CONTRACT.md` 与 `task context`。
- [Commands](https://opencode.ai/docs/commands/)：`.opencode/commands/<name>.md`，`description` frontmatter + `$ARGUMENTS`。
- [Agents](https://opencode.ai/docs/agents/)：当前不生成 `.opencode/agents/`；角色由会话按 workflow `steps` 执行。
- [OpenCode CLI](https://opencode.ai/docs/cli/)：`opencode run <message>`，可用于 `harness loop` 的无头 worker，提示词通过 `{prompt}` 文件传入。

工具是否已安装由 doctor 检查 PATH；它不会登录、调用模型或证明当前工具版本完整支持某项功能。单元测试不调用模型。
