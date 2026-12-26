"""Static project-scaffold content shipped by starlink-harness 0.10.

The text here is project-neutral.  Project facts belong in .harness/project.md
and profile.json, never in this module.
"""


PROMPTS_README = """# prompts/

这里只放**任务文档的参考模板**，不是新的规则来源，也不是角色/workflow 系统。

- 通用协作规则只在 `.harness/CONTRACT.md`。
- 内置角色在 `.harness/roles/*.md`；内置 workflow 在 `.harness/workflows/*.md`。
- 用户新增或覆盖的定义放 `.harness/custom/{roles,workflows}/*.json`。
- `task new` / `delegate` 会按代码生成正式文件；这里的 Markdown 模板仅供参考，不会自动读取。

完成证据仍由 `check` / `runs` 提供。
"""

TASK_BRIEF_TEMPLATE = """# {title}

任务类型：{kind}

## 目标与范围

{title}

## 验收标准

{acceptance}

## 约束与非目标

- 先读 `.harness/CONTRACT.md`、`.harness/project.md` 和 `.harness/profile.json`。
- 只修改任务范围内的文件；不得改 gate 配置绕过检查。
- 不提交、不部署，除非当前任务明确授权。

## 工作流

{workflow}
"""

TASK_PLAN_TEMPLATE = """# 执行计划

## 目标

## 步骤

1. 

## 涉及文件 / 所有权

## 依赖与风险

## 验证方式（命令与预期）
"""

TASK_CONTEXT_TEMPLATE = """# 续接上下文

## 任务目标 / 当前状态

## 发现（含证据/来源）

## 决策

## 证据 / 已验证结果

## 阻塞 / 未决问题

## 下一步
"""

SUBTASK_HANDOFF_TEMPLATE = """# {title}

父任务：{task_id}
角色：{role}
负责范围：{scope}
依赖：{dependencies}

输入：`.harness/tasks/{task_id}/brief.md`、`context.md` 和依赖子任务的 `result.md`。

## 要求

- 只修改分配范围；不要改其他文件和 `.harness` 状态文件。
- 完成后写入同目录 `result.md`：成果、验证证据、风险、未决问题。
- 需要独立审查时，由 reviewer 另写 `review.md`。
"""

SUBTASK_RESULT_TEMPLATE = """# 子任务结果

## 成果

## 验证证据（命令 / 输出 / 日期）

## 风险与未决问题
"""

REVIEW_TEMPLATE = """# 独立审查

## 结论（可交付 / 需修改 / 阻塞）

## 发现（严重度 / 位置 / 触发条件 / 影响 / 建议）
"""

DELIVERY_TEMPLATE = """# 交付说明

## 变更

## 原因

## 验证证据

## 限制与风险

## 回滚方式
"""

PROMPT_TEMPLATES = {
    "task-brief.md": TASK_BRIEF_TEMPLATE,
    "task-plan.md": TASK_PLAN_TEMPLATE,
    "task-context.md": TASK_CONTEXT_TEMPLATE,
    "subtask-handoff.md": SUBTASK_HANDOFF_TEMPLATE,
    "subtask-result.md": SUBTASK_RESULT_TEMPLATE,
    "review.md": REVIEW_TEMPLATE,
    "delivery.md": DELIVERY_TEMPLATE,
}


HARNESS_README = """# starlink-harness 项目目录

本目录是装在业务仓库里的工程 Harness 壳。现有核心结构保持不变；项目分析、任务索引、
日志、规范包和 workflow/role 元数据都通过 CLI / 文件提供。当前不安装内置 skill 或 MCP。

| 路径 | 用途 |
|---|---|
| `CONTRACT.md` | 通用工程协作契约 |
| `project.md` | 一页入口：项目摘要 + 规则优先级 + 导航 |
| `profile.json` | 机器可读项目事实（analyze 生成） |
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
4. 当前任务的 `brief.md` → `task.json` → `plan.md` → `context.md`
5. `task context <id> --role <role>` 返回的 `standards.must_read`（只读与当前 workflow/role 相关的条目）

## 规则

- 不要移动或重命名现有路径；新能力是加法。
- 不要编辑 `.harness/manifest.json`；它管理 kit 受管文件的哈希。
- 默认角色/流程文件由 Harness 维护；自定义新增或覆盖用 `.harness/custom/`，覆盖必须写 `overrides`。
- workflow 的 `steps[].uses` 只是能力引用声明（skill / mcp / doc 等）；宿主未确认时不要声称已经调用。
- analyze 生成 `profile.json` 和 `project.md` 摘要；人工补充写在 `project.md` 的人工区。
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
"""

HARNESS_README_V06_SHA256 = "1fda5bc8156decb046c8cffac7d1e8a6c00cef6445b61426c76252847b1cd139"
HARNESS_README_V07_SHA256 = "1c6b3d0b26d4cea89f2f794d0b2ecccb2437104668aa830a4bd4543c29beec0f"
HARNESS_README_V010_SHA256 = "042a7d4066bad6392fbd08c932f3a0c9bf66757aae5250b62350777a095e91c8"
HARNESS_README_V101_SHA256 = "273f9a9c35438d8f4f48ef748277f8c391aaccf33be314eefbc605a7a0fcb8b9"
HARNESS_README_V101B_SHA256 = "877ee6ccb9637b200c06e418cd10acebc5e1839ac363400aa0deb8f4842f419b"
HARNESS_README_V101C_SHA256 = "385051d7bbd0268399a17df95ce1fdd9f437827948faa4a0b6c070d1f2625bd6"
HARNESS_README_V101D_SHA256 = "f24fd708da2b991efe8f16904ab3281bdec4e5fe6c24d4a3cdc5feda9a3a5293"
HARNESS_README_V101E_SHA256 = "0f4da9615d49330c31a7c0d6f36117ec398987ec208386202ee39d0a94704ac4"

LOGS_README = """# logs/

本目录记录**跨任务事件**；它不是任务状态的事实源。

- `events.jsonl`：append-only，每行一个 JSON 事件。
- 事件只存元数据（事件名、task/subtask/run id、时间、gate 结果摘要）；不写密钥、全文 prompt 或 token。
- 每个 task 的完整 run 证据仍在 `.harness/tasks/<id>/runs/<run-id>/`，**不移动、不复制**。
- gate-*.txt / worker.txt / prompt.md / check.json / worker.json 在写入时自动脱敏，
  常见敏感片段改写为 `[REDACTED:KIND]`（原文不会另存到备份）。
- `archive/` 预留给后续轮转（本版不强制）。
- 可用 `logs` 事件来追踪 `task.created`、`check.finished`、`loop.finished`、`task.finished` 等。

## 查看与安全

```bash
python3 .harness/run.py logs summary                 # 最近检查 + 任务概览 + 脱敏审计
python3 .harness/run.py logs show <task-id>          # 最新/指定 run 的文件与检查
python3 .harness/run.py logs audit                   # 找旧日志里疑似敏感值
python3 .harness/run.py logs sanitize                # 给旧日志脱敏（不可撤销，不留明文备份）
```

自动脱敏是**尽力而为的安全网**，不是“绝对安全”的证明；提交/分享前仍应人工扫一眼。
"""

LOGS_README_V05_SHA256 = "61c97cf4089c3b89285f52f5eccde5803f64fabed271cb0b7dfb570573223f13"
LOGS_README_V101_SHA256 = "2d58bee7e487a2c86548c89be1e21db8135a655d1f7fe2beaf31c2733c56ae1a"
