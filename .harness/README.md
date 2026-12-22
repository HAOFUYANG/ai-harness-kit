# ai-harness-kit 项目目录

本目录是装在业务仓库里的工程 Harness 壳。现有核心结构保持不变；项目分析、任务索引、
日志、规范包和 workflow/role 元数据都通过 CLI / 文件提供。当前不安装内置 skill 或 MCP。

| 路径 | 用途 |
|---|---|
| `CONTRACT.md` | 通用工程协作契约 |
| `project.md` | 一页入口：项目摘要 + 规则优先级 + 导航 |
| `profile.json` | 机器可读项目事实（analyze 生成） |
| `analysis/` | 详细项目分析：overview / architecture / conventions / quality / ownership / risks / glossary / notes |
| `roles/` | 默认角色 prompt；`index.json` 是合并默认与自定义角色后的元数据 |
| `workflows/` | 默认 workflow prompt；`index.json` 是结构与引用元数据 |
| `custom/` | 用户自定义角色、工作流、标准包（`standards/` + `standards_catalog.json`）及提示词；升级不覆盖 |
| `prompts/` | 任务文件参考模板；通用规则只看 `CONTRACT.md` |
| `tasks/` | 任务账本；`task.json` 是唯一状态源，`index.json` 是派生索引 |
| `tasks/<id>/runs/` | 真实运行证据（不移动到 logs） |
| `tasks/<id>/progress.auto.json` | 自动派生的当前进度/过期检查/下一步（不作为验收证据） |
| `standards/` | 已安装的标准包；`task context` 按 workflow/role 选择要读的规范 |
| `logs/events.jsonl` | 跨任务 append-only 事件账本 |
| `logs/README.md` | 日志说明（现有 run 日志仍在 tasks/<id>/runs） |
| `runtime/harnesskit/` | 随项目携带的 stdlib runtime |
| `backups/`, `.lock/` | 安装/升级备份与运行期锁 |

## 阅读顺序

1. `CONTRACT.md`
2. `project.md`
3. `profile.json`（先看 `confidence` / `gaps`）
4. `analysis/index.json` 中与本角色相关的 topic
5. 当前任务的 `brief.md` → `task.json` → `plan.md` → `context.md`
6. `task context <id> --role <role>` 返回的 `standards.must_read`（只读与当前 workflow/role 相关的条目）

## 规则

- 不要移动或重命名现有路径；新能力是加法。
- 不要编辑 `.harness/manifest.json`；它管理 kit 受管文件的哈希。
- 默认角色/流程文件由 Harness 维护；自定义新增或覆盖用 `.harness/custom/`，覆盖必须写 `overrides`。
- workflow 的 `steps[].uses` 只是能力引用声明（skill / mcp / doc 等）；宿主未确认时不要声称已经调用。
- `analysis/` 由 analyze 生成；人工补充放 `analysis/notes.md` / `project.md`。
- `task.json` 是任务状态的唯一事实源；`tasks/index.json` 可重建，不手写。
- 只有 `check` 通过且负责人确认业务验收后，才可 `task finish`。

## 常用命令

```bash
python3 .harness/run.py status
python3 .harness/run.py doctor
python3 .harness/run.py analyze --refresh
python3 .harness/run.py task list
python3 .harness/run.py task next
python3 .harness/run.py check <task-id>
python3 .harness/run.py logs summary
```
