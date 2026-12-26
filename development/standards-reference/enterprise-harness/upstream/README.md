# Upstream reference files

这里保留从 `asset-vault-master` 导入的入口性文档，便于追溯规范背后的铁律和执行协议。

- `CLAUDE.md`：上游的项目总纲（铁律、执行协议、设计文档路径要求）；已把规范正文链接改到
  源码仓库的 `standards/enterprise-harness/design-rules/` 和本目录的 `../gates/`。
- `harness/AGENTS.md`：上游 harness 入口指引。
- `harness/skills/enterprise-harness/SKILL.md`：上游 OpenCode/Claude skill 原稿。

这些文件仅作为标准包来源与规则语义的参考，**不是 starlink-harness 的项目入口**。
它们没有接入当前的 workflow，也不应覆盖根目录的 `CLAUDE.md` / `AGENTS.md`。
原始 hooks / gates 也不在这里自动启用。原参考文档里的相对链接已改为指向当前仓库位置；具体运行前仍需按项目适配。
