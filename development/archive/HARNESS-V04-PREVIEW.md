# starlink-harness v0.4 本地预览版 — 搭建结果

> **v0.7.0 注：内置 skill 与内置 MCP 已移除；本文相关段落仅作历史记录。**


日期：2026-12-19

## 已完成

1. **改进源码**：[starlink-harness](/Users/haofuyang/Desktop/Harness/starlink-harness) 本地分支 `feat/harness-kit-v0.4-preview`，版本 `0.4.0`（未提交、未推送）。
2. **升级 demo**：[vue3-element-admin-master](/Users/haofuyang/Desktop/Harness/vue3-element-admin-master) 的 `.harness` 已从 0.3.1 升级到 0.4.0，77 个文件改动、0 冲突，升级前备份：
   `.harness/backups/20261219T083724-98e0db0a.json`。
3. **验证**：52 个 Python 测试在原生 arm64 Python 3.11 下全部通过（包含 6 个新 v0.4 测试）；
   OpenCode MCP 显示 `✓ harness connected`；`status` drift=[]。
4. 旧路径全部保留：`tasks/<id>/runs` 未移动；`roles/*.md`、`workflows/*.md`、`task.json` 等旧语义保留。

## demo 当前状态

- `kit_version` / `project_version`：`0.4.0`
- 工具：`["opencode"]`
- `doctor` gates：`typecheck, lint, format, style, build`
- `doctor` 警告：`未发现 test 脚本或可确认的测试命令；不要宣称已有自动化测试。`
- `analysis.stale`：false
- 识别技术栈：Vue、TypeScript、Element Plus、Pinia、Vue Router、Vite、UnoCSS、Axios、ESLint、Prettier、Stylelint
- 包管理器：pnpm@10.34.5；Node ^24.0.0
- 6 个内置 skill 已安装到 `.opencode/skills/`
- `.opencode/opencode.jsonc` 已注册 `harness` MCP；`opencode mcp list` → `✓ harness connected`
- 9 个 harness subagent agents 仍可被 `opencode debug agents` 看到

## 读哪些文件

- 一页入口：`.harness/project.md`
- 机器事实：`.harness/profile.json`
- 项目分析：`.harness/analysis/{overview,architecture,conventions,quality,ownership,risks,glossary}.md`
- 任务索引：`.harness/tasks/index.json`
- 角色/流程元数据：`.harness/roles/index.json`、`.harness/workflows/index.json`
- 内置 skill/MCP 索引：`.harness/skills/index.json`、`.harness/mcp/index.json`
- 设计说明与使用：`starlink-harness/development/releases/v0.4-preview.md`

## 主要新能力（已实现）

| 能力 | 位置 | 说明 |
|---|---|---|
| 项目分析 | `profile.json` + `analysis/` | `analyze` 只读扫描，不跑项目命令；事实带 sources / confidence / gaps / risks |
| Task 管理 | `task.json` + `tasks/index.json` | 新增 `--depends-on/--priority/--tag`、`task next`；索引派生可重建；状态源仍是 task.json |
| 记忆管理 | `.harness/memory/` | index + decisions/lessons/inbox 骨架（本版未实现 CLI 写入） |
| 日志管理 | `.harness/logs/events.jsonl` | 跨任务 append-only 事件；现有 run 证据仍在 `tasks/<id>/runs` |
| Workflow | `workflows/index.json` | roles / steps / artifacts / subagent_policy / version |
| SubAgent | `roles/index.json` + subtasks | `review_required`、`review.md`、`task review`；不新增 subtask.json |
| 角色 Prompt | `roles/*.md`、`prompts/` | 角色 prompt 已补充 profile/analysis 读取；共享规则与 7 个任务模板 |
| 内置 Skill | `.opencode/skills/harness-*/` | 6 个，纳入 manifest 受管；`skills/index.json` 标 builtin |
| 内置 MCP | `runtime/harnesskit/mcp_server.py` + `opencode.jsonc` | stdio，只读 8 个工具；首版不给 MCP 写权限 |

## 使用

```bash
cd /Users/haofuyang/Desktop/Harness/vue3-element-admin-master
python3 .harness/run.py status
python3 .harness/run.py doctor
python3 .harness/run.py analyze --refresh --dry-run
python3 .harness/run.py task next
opencode mcp list
```

## 还没做的（后续版本）

- memory CLI（add/search/approve）与自动 recall；
- 日志轮转 / archive / logs tail CLI；
- workflow 可执行引擎；subagent 自动调度（受宿主能力约束）；
- repo-wiki 扩展接入与 `wiki/index.json` 生成；
- `.opencode/skills` 以外工具的内置 skill 适配（当前仅 opencode 模式）；
- 自动执行 gates 验证（仍须用户/agent 显式 `check`，未假称已验证）。
