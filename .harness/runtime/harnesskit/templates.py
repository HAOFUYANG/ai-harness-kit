"""Tool-neutral contracts; native adapters are intentionally small."""
from . import __version__

TOOLS = ("claude", "codex", "opencode", "trae")
ROLES = {
    "lead": ("研发负责人", "拆解目标、依赖和验收；分配文件所有权；整合结果并交付。"),
    "product": ("产品经理", "明确用户、场景、范围、非目标和可观察的验收标准；消除需求歧义。"),
    "researcher": ("产品与技术调研", "优先一手来源，记录链接、日期、证据、推断和未知；产出比较与建议。"),
    "architect": ("架构师", "阅读现状，比较方案；记录接口、数据迁移、兼容性、风险和回滚决策。"),
    "frontend": ("前端工程师", "按既有组件和交互实现；检查空态、错误态、可访问性和响应式布局。"),
    "backend": ("后端工程师", "维护接口和数据契约；考虑幂等、鉴权、并发、可观测性和兼容。"),
    "developer": ("开发工程师", "按任务需要承担前端、后端或全栈实现；读适用 skill 和约定，写实现与必要测试。"),
    "qa": ("测试工程师", "围绕验收和风险验证；记录命令、退出码、证据与未覆盖场景。"),
    "reviewer": ("代码审查", "独立检查正确性、回归和安全；每条发现包含位置、触发条件、影响和建议。"),
    "devops": ("交付与运维", "核对构建、配置、迁移和部署步骤；交付可观测性、回滚与运行手册。"),
}
WORKFLOWS = {
    "quick": {
        "title": "快速研发", "roles": ["lead", "backend", "qa"],
        "steps": [
            {"title": "阅读相关实现和项目约定，明确最小验收", "roles": ["lead", "backend"]},
            {"title": "实现最小完整改动", "roles": ["backend"]},
            {"title": "执行相关检查，复核差异并交付", "roles": ["backend", "qa", "lead"]},
        ],
        "deliverables": ["实现与必要测试", "验证记录", "交付说明"],
        "required_artifacts": ["brief.md", "context.md", "delivery.md"],
        "context_policy": {
            "strategy": "minimal-just-in-time", "search_scope": "targeted",
            "required_reads": ["验收标准原文", "目标文件与直接调用方", "最近的相关测试", "目标文件附近的局部约定"],
            "deferred_reads": ["全量项目分析", "整份标准包", "历史 run 日志"],
            "required_evidence": [],
            "escalate_if": ["跨模块改动", "公共接口变更", "数据库 schema / 数据迁移", "安全或权限敏感", "不可逆操作"],
            "standard_packs": ["enterprise-harness"],
        },
    },
    "complex": {
        "title": "复杂场景", "roles": ["product", "architect", "lead", "frontend", "backend", "qa", "reviewer", "devops"],
        "steps": [
            {"title": "调查系统边界和需求，列出未知与风险", "roles": ["product", "architect", "lead"]},
            {"title": "编写方案、接口契约、里程碑和回滚策略", "roles": ["architect", "lead", "devops"]},
            {"title": "按依赖拆解子任务，分配互斥文件范围", "roles": ["lead"]},
            {"title": "逐阶段实现、验证和集成，更新上下文", "roles": ["frontend", "backend", "qa", "lead"]},
            {"title": "独立审查并关闭阻塞问题，准备交付和回滚", "roles": ["reviewer", "devops", "lead"]},
        ],
        "deliverables": ["架构决策与执行计划", "子任务交接与实现", "回归和审查证据", "迁移及回滚说明"],
        "context_policy": {
            "strategy": "survey-then-decide", "search_scope": "broad-then-targeted",
            "required_reads": ["需求边界与验收原文", "架构与接口/数据契约", "依赖与文件所有权", "风险、迁移与回滚", "相关标准条目与项目既有约定"],
            "deferred_reads": ["原始任务日志（按需定位）"],
            "required_evidence": ["requirements", "architecture", "risks"],
            "escalate_if": [],
            "standard_packs": ["enterprise-harness"],
        },
    },
    "bugfix": {
        "title": "Bug 修复", "roles": ["lead", "backend", "qa", "reviewer"],
        "steps": [
            {"title": "记录环境、输入、预期与实际，建立最小复现", "roles": ["backend", "qa"]},
            {"title": "定位根因并验证假设，确定影响范围", "roles": ["backend", "lead"]},
            {"title": "实施最小修复，补充能防止复发的测试", "roles": ["backend"]},
            {"title": "执行复现与相关回归，审查相邻路径并交付", "roles": ["qa", "reviewer", "lead"]},
        ],
        "deliverables": ["复现与根因", "修复与回归测试", "验证记录与影响范围"],
        "context_policy": {
            "strategy": "evidence-first", "search_scope": "failure-chain",
            "required_reads": ["环境、输入、预期与实际结果", "最小复现步骤", "失败日志的关键错误", "相关调用链与最近改动", "根因及验证证据", "回归测试与相邻路径"],
            "deferred_reads": ["全仓架构调查", "无关模块", "全部历史日志"],
            "required_evidence": ["reproduction", "root_cause", "regression"],
            "escalate_if": ["影响多个模块", "数据一致性或安全敏感", "不可逆操作"],
            "standard_packs": ["enterprise-harness"],
        },
    },
    "starlink-task": {
        "title": "Starlink 代码研发", "command": "starlink-task",
        "roles": ["lead", "developer", "qa", "reviewer"],
        "steps": [
            {"id": "scope", "title": "对齐目标、验收和前端 / 后端 / 全栈边界，定位目标代码与项目约定",
             "description": "开发工程师核对现有行为、接口或交互契约；范围不明的先记录并确认。只有任务有 depends_on、与旧任务在文件/接口/tag 上重叠或属于重复故障时，才用 task list 找相关历史任务，读其 delivery.md、context.md 与最近通过检查；其他历史不默认读取。",
             "roles": ["lead", "developer"]},
            {"id": "skill-plan", "title": "读取 workflow skill 与适用规范，写实现方案和验证计划",
             "description": "读取 `.harness/skills/starlink-task/SKILL.md`；按需读前端/后端标准，在 plan.md 写清步骤、文件范围、契约和验证点。",
             "roles": ["developer"],
             "uses": [{"type": "skill", "target": "starlink-task"}]},
            {"id": "implement", "title": "实现前端、后端或全栈代码及必要测试",
             "description": "按确认的方案与 skill 实现，接口、数据、组件与调用方一起维护。",
             "roles": ["developer"]},
            {"id": "verify", "title": "运行相关检查与测试，修复失败并复核差异",
             "description": "记录实际命令和结果；失败回到实现，不得跳过检查后宣称通过。",
             "roles": ["developer", "qa"]},
            {"id": "review", "title": "独立审查并关闭阻塞问题",
             "description": "检查正确性、回归、安全和验收证据，留下审查结论。",
             "roles": ["reviewer"]},
            {"id": "deliver", "title": "负责人确认业务验收并完成交付",
             "description": "审查 collect 后重新 check（delegate 会清除旧 last_check），核对证据、风险和未决问题后执行 finish。",
             "roles": ["lead"]}
        ],
        "deliverables": ["前端 / 后端 / 全栈实现与必要测试", "实现与验证证据", "审查结论与残余风险", "交付说明"],
        "context_policy": {
            "strategy": "engineering-first", "search_scope": "targeted",
            "required_reads": ["验收标准原文", "目标代码、直接调用方与相关测试", "项目约定与适用 skill", "接口、数据或交互契约（按改动面）", "适用的标准条目", "相关历史任务的交付与验证证据（仅在依赖、文件/接口重叠或重复故障时）"],
            "deferred_reads": ["无关模块", "整份标准包", "无关历史任务", "历史 run 日志（仅排障或审计时）"],
            "required_evidence": ["implementation", "verification"],
            "escalate_if": [],
            "standard_packs": ["enterprise-harness"],
        },
        "subagent_policy": {"allowed": True, "required": False, "review_required": True},
        "skill_files": [".harness/skills/starlink-task/SKILL.md"],
    },
    "research": {
        "title": "产品调研", "roles": ["product", "researcher", "architect", "reviewer"],
        "steps": [
            {"title": "明确决策问题、目标用户、时间范围与比较维度", "roles": ["product", "researcher"]},
            {"title": "检索一手资料，记录来源链接、采集日期和适用范围", "roles": ["researcher"]},
            {"title": "区分事实、推断与未知，比较成本、收益和风险", "roles": ["researcher", "architect"]},
            {"title": "提供建议、替代方案、验证实验和决策条件", "roles": ["product", "architect", "reviewer"]},
        ],
        "deliverables": ["来源清单与证据", "对比矩阵", "建议与待验证假设"],
        "context_policy": {
            "strategy": "sources-first", "search_scope": "source-led",
            "required_reads": ["决策问题与比较维度", "一手来源与日期", "事实、推断与未知"],
            "deferred_reads": ["无关资料全文"],
            "required_evidence": ["sources", "comparison"],
            "escalate_if": [],
            "standard_packs": ["enterprise-harness"],
        },
    },
}

CONTRACT = """# 工程协作契约

先读项目原有约定，再按当前 workflow 的 `context_policy` 读取。
上下文入口是 `python3 .harness/run.py task context <id> --role <role>`：它只做导航与摘要，
不是事实源。quick 只做最小按需检索，bugfix 沿复现→日志→根因→回归，complex 先调查边界、
架构、契约和风险再定向深读；starlink-task 由 developer 读取 workflow skill 后实现前端、后端或全栈改动，
经 QA 验证和 reviewer 独立审查；出现升级条件时提示改用 complex；信息不足时补读原文并记录假设。
项目已有具体规则优先于此通用模板。开始任务前明确目标、范围、可检验的验收和约束。
通用规范来自 `.harness/standards/`，具体要读哪些由 `task context` 的 `standards.must_read` 给出；
只读取当前 workflow / role 选中的文档，引用时注明文档路径和规则 ID。技术栈不匹配时只借鉴检查方法。

`roles/index.json` 与 `workflows/index.json` 是合并后的结构元数据，不替代原文；
不要用 `project.md` 的人工区替代 `check` 的真实检查证据。

## 执行与上下文
- 快速任务直接实施并验证；复杂任务先维护 plan.md，逐阶段更新 context.md。
- 每个任务位于 `.harness/tasks/<id>/`；读取 brief.md、task.json 和历史证据后继续。
- 按 `context_policy` 阅读；摘要或补读提示不能替代验收原文、失败日志和真实源码。
  quick 不因求快跳过验收/检查；信息不足时停下补读，不要用猜测填空。
- `task context` 省略 `--role` 时默认使用 `lead`（该 workflow 无 `lead` 时用其首个角色），
  并返回该角色参与的 `steps`、自动加载对应角色 prompt；需要换角色时显式传 `--role <角色>`。
- workflow 的 `required_evidence` 必须在 finish 前用
  `python3 .harness/run.py task evidence <id> <key> --source <...> --summary <...>` 记录；
  review_required 的工作流必须完成带 review.md 的子任务并 collect。
- 任务状态每次变化会自动刷新 `progress.auto.json`；用
  `python3 .harness/run.py task progress <id>` 查看派生进度、过期检查和下一步。
  它是 task.json 的投影，不是验收证据，不要把它当作完成证明。
- Loop：Observe → Plan → Act → Verify → Review。每轮记录假设、动作、证据、下一步。
- checks 通过表示机械检查通过，不等于业务验收；只有人工核验验收、交付物及子任务后才能 finish。
- Bug 修复先复现、定位根因；调研保留来源及日期，区分事实、推断和未知。
- 不把测试跳过、进程退出 0 或 Agent 自述作为交付成功的充分证据。
- `.harness/profile.json` 的 `verified` 来自配置/实测；`inferred` / `unknown` 只能当假设。
- 交付前写清改了什么、运行了什么、输出是什么、仍有什么风险；不得篡改 gate、测试、验收标准或配置来使检查通过。
- 更新 Harness 自身用 `/harness-update` 或 `python3 .harness/run.py update ...`；不要手改
  `.harness/tasks` 或受管文件解决冲突。升级后的 `protected_unchanged` 必须为 true。

## 标准与交接
- 通用规范装在各项目的 `.harness/standards/`；先看 `task context` 的 `standards.must_read`，只按当前 workflow / role 选读。
- 引用规范时写文档路径和规则 ID（如 API-001）；技术栈不匹配时只借鉴方法，不照搬实现约束。
- 只修改分配范围；范围外问题写入 context/result 交给主 Agent。scope 是协作约定，不是权限隔离，不能据此运行危险操作。
- 子任务输入只有 handoff.md 及其显式引用，输出 result.md；不要写原始聊天记录、密钥或 token。
- 看不到依赖结果或验收标准有歧义时先报告，不要自行扩大范围。
- 任务中断或换人时用 `task checkpoint <id> --summary ... --next ...` 写结构化进度；
  `task handoff <id> --by <你> --to <接手人> ...` 会追加 `handoffs/H-*.md` 并设置 owner。
- `progress.auto.json` 自动写入 state/next_actions；人工补充的 checkpoint 与它分开保存。
- `progress.json` / `handoffs/` 只是进度，不是通过证明；验证仍以 `check` 的 runs/last_check 为准。

## 角色与子 Agent
- 内置角色在 `.harness/roles/`，内置工作流在 `.harness/workflows/`；用户新增或覆盖的定义在
  `.harness/custom/{roles,workflows}/`。以 `roles/index.json` 与 `workflows/index.json` 的 `prompt` 为准。
- 工作流步骤可以用 `uses` 声明 skill、mcp、doc 等引用；这些只是引用声明，不是自动执行。
  宿主工具是否具备该 capability、是否允许调用，仍需按实际环境确认。
- 子任务必须写明目标、输入、依赖、负责文件、验收、输出路径；主 Agent 负责整合和复核。
- 并行修改使用独立 worktree 或互不重叠的文件所有权；不覆盖他人未提交改动。
- 原生子 Agent 仅在当前工具已支持、已启用且本次任务授权范围内调用。
- 不具备原生调度时，把 handoff.md 交给独立会话或同一 Agent 串行按角色执行，明确实际方式。
- 子 Agent 返回 result.md（成果/证据/风险/未决问题）；主 Agent collect 后再集成。

## 质量与交付
- 以项目实际 lint/test/build 命令为门禁，命令在 `.harness/config.json` 显式配置。
- 只执行受信任的项目命令；配置不是沙箱。不得自动放宽工具权限或绕过审批。
- 每轮有时限、总轮数上限和停滞检查；失败保留证据，阻塞时明确所需输入。
- 未经当前任务授权不部署、不发布、不发送外部消息、不提交密钥。
- 交付说明包含变更、原因、验证、限制和必要的回滚方式。
"""


STARLINK_TASK_SKILL = """# Starlink Task 开发工程师 Skill

这是 `starlink-task` workflow 附带的 skill 文档。`task context` 会把它放进 `must_read`，供开发工程师在实现前读取。它适用于前端、后端或全栈改动。

## 开发工程师职责

- 先核对目标、验收、范围和非目标；明确改动属于前端、后端还是全栈，列出受影响的文件、接口、数据与交互。
- 先读项目约定、`profile.json` 和相关标准；不根据经验臆测框架或规范。
- 将实现步骤、文件所有权、风险和验证点写进 `plan.md`，并持续更新 `context.md`。
- 开发时同时维护必要的测试、错误态、数据/接口契约和调用方；不把问题丢给下游角色。
- 运行项目真实配置的 gates；保存命令、结果和残余风险，检查通过后仍需负责人确认业务验收。

## 历史开发任务记录

默认不读取其他历史任务。只在以下情况定向读取：

- 当前任务通过 `depends_on` 依赖其他任务；
- 当前改动与旧任务的同一文件、接口、数据或 tag 重叠；
- 正在处理同类重复故障，需要查看以前的根因和修复记录。

先用 `task list` 找到相关任务，再读它的 `delivery.md`、`context.md`、最近通过的 `check` 和相关 handoff；
只读与当前验收有关的部分。不要默认加载全部历史任务、事件日志或 run 日志。

## Skill 接入

- `starlink-task.md` 的 `skill-plan` 步骤声明了 `uses: skill:starlink-task`，而本文件就是对应的 workflow skill。声明只表示“应读取/使用”，不是自动执行。
- 宿主工具支持 skill 且本次任务已授权时，按宿主的 skill 调用方式加载；否则把本文件当作文档读取，并按其中步骤手动执行，在交付中如实说明。
- 若步骤还声明了其他 skill、mcp 或 doc：先读其说明，确认能力和权限；无法访问或未授权时记录缺口，不要声称已经调用。
- 不扩大 skill 的权限或范围，不读取与当前任务无关的外部系统。

## 完成前检查

- 验收标准均有实现、测试或命令证据。
- `check` 通过、`implementation` / `verification` 证据已记录。
- 需要独立审查时，已完成 reviewer 子任务并 `collect`；delegate 会清除旧检查，collect 后重新 `check`，最后由负责人确认 `finish`。
"""


COMMON_ROLE_GUIDANCE = (
    "先读 `.harness/CONTRACT.md`；用 `task context <id> --role <role>` 查看当前必须读的文件。\n"
    "只在分配范围内修改，输出成果、证据、风险、未决问题和下一步。\n"
)


def role_text(key, role=None):
    if role is None:
        title, goal = ROLES[key]
    else:
        title, goal = role["title"], role["description"]
    return (
        f"# {title} ({key})\n\n{goal}\n\n"
        "输入：任务 brief.md、相关代码、上下文和依赖结果。\n"
        + COMMON_ROLE_GUIDANCE
    )


def _step_for_text(step, index):
    """Render both legacy string steps and structured v0.11 steps."""
    if isinstance(step, str):
        return f"{index}. {step}"
    title = str(step.get("title") or step.get("name") or "").strip()
    description = str(step.get("description") or "").strip()
    line = f"{index}. {title}"
    if description:
        line += f" — {description}"
    refs = []
    for ref in step.get("uses") or []:
        if isinstance(ref, dict):
            target = str(ref.get("target") or ref.get("id") or "")
            suffix = ("." + str(ref["tool"])) if ref.get("tool") else ""
            refs.append(f"{ref.get('type', 'reference')}:{target}{suffix}")
        else:
            refs.append(str(ref))
    if refs:
        line += "\n   - 建议引用（声明，不是自动执行）：" + "、".join(refs)
    if step.get("roles"):
        line += "\n   - 参与角色：" + ", ".join(str(role) for role in step["roles"])
    return line


def workflow_text(key, workflow=None):
    if workflow is None:
        workflow = WORKFLOWS[key]
    steps = "\n".join(_step_for_text(step, i) for i, step in enumerate(workflow["steps"], 1))
    policy = workflow.get("context_policy") or {}
    policy_lines = ""
    if policy:
        policy_lines = (
            "\n## 上下文策略\n\n"
            f"- 策略：{policy.get('strategy', 'targeted')}；检索范围：{policy.get('search_scope', 'targeted')}\n"
            f"- 必读：{'；'.join(policy.get('required_reads') or []) or '当前任务相关材料'}\n"
            f"- 默认暂缓：{'；'.join(policy.get('deferred_reads') or []) or '无'}\n"
            f"- finish 前需记录的 evidence key：{', '.join(policy.get('required_evidence') or []) or '无'}\n"
            f"- 升级为 complex 的情况：{'；'.join(policy.get('escalate_if') or []) or '不适用'}\n"
        )
        if policy.get("standard_packs"):
            policy_lines += (
                f"- 标准包：{', '.join(policy['standard_packs'])}；"
                "`task context` 会按当前 workflow / role 返回 `standards.must_read`。\n"
            )
    review = "本工作流在交付前需要独立审查并留下 review.md。\n" if (
        (workflow.get("subagent_policy") or {}).get("review_required")) else ""
    skill_line = ""
    if workflow.get("skill_files"):
        skill_line = ("\n## 工作流 Skill\n\n"
                      + "\n".join(f"- `{path}`" for path in workflow["skill_files"])
                      + "\n先读这些文档。`uses` 只是声明，不是自动执行；具体权限仍由宿主确认。\n")
    return (f"# {workflow['title']}\n\n"
            "通用约束见 `.harness/CONTRACT.md`；本文件只列本 workflow 的步骤、上下文策略和交付要求。\n\n"
            f"建议角色：{', '.join(workflow['roles'])}\n\n"
            f"{steps}\n\n交付物：{'；'.join(workflow['deliverables'])}。\n"
            f"{policy_lines}{review}{skill_line}")


def workflow_command_name(kind, workflow=None):
    workflow = WORKFLOWS[kind] if workflow is None else workflow
    return str(workflow.get("command") or f"harness-{kind}")


def task_entrypoints(tools):
    """Only project-local, documented discovery paths; never mutate user homes."""
    entries = []
    for kind in WORKFLOWS:
        name = workflow_command_name(kind)
        if "claude" in tools:
            entries.append({"tool": "claude", "kind": kind, "invoke": f"/{name}",
                            "path": f".claude/commands/{name}.md"})
        if "opencode" in tools:
            entries.append({"tool": "opencode", "kind": kind, "invoke": f"/{name}",
                            "path": f".opencode/commands/{name}.md"})
        if "codex" in tools:
            entries.append({"tool": "codex", "kind": kind, "invoke": f"${name}",
                            "path": f".agents/skills/{name}/SKILL.md"})
    return entries


def update_entrypoints(tools):
    """The separate /harness-update entrypoint (not a task workflow)."""
    entries = []
    if "claude" in tools:
        entries.append({"tool": "claude", "invoke": "/harness-update",
                        "path": ".claude/commands/harness-update.md"})
    if "opencode" in tools:
        entries.append({"tool": "opencode", "invoke": "/harness-update",
                        "path": ".opencode/commands/harness-update.md"})
    if "codex" in tools:
        entries.append({"tool": "codex", "invoke": "$harness-update",
                        "path": ".agents/skills/harness-update/SKILL.md"})
    return entries


def update_command_text(tool):
    description = "安全更新当前项目的 starlink-harness，保护已存在的任务等存量数据"
    if tool == "codex":
        header = f"---\nname: harness-update\ndescription: {description}。\n---\n"
        request = "更新源路径来自本次用户消息中随技能提供的描述；如果消息里没有路径，就读取 `.harness/update.json` 的 source，仍没有则询问用户。"
    else:
        hint = "argument-hint: [新的 harness 源路径，可空]\n" if tool == "claude" else ""
        header = f"---\ndescription: {description}\n{hint}---\n"
        request = ("用户提供的更新源（可空；作为路径文本，不直接作为 shell 代码）：\n\n"
                   "$ARGUMENTS")
    return header + f"""
# Harness 更新入口

{request}

这是更新 Harness 自身能力的入口，不是业务功能任务，不要用 `task new` 创建任务。
不要手删、重置或改写 `.harness/tasks`、
`.harness/logs/events.jsonl` 或 `.harness/project.md` 的人工补充区。

1. 在项目根目录读取 `.harness/manifest.json` 与 `.harness/update.json`。确认项目已经初始化。
2. 预检：用户提供了更新源时先运行
   `python3 .harness/run.py update --dry-run --source "<路径>"`；
   没有提供、但 `.harness/update.json` 或 HARNESS_UPDATE_SOURCE 有源时运行
   `python3 .harness/run.py update --dry-run`。
   若完全没有更新源，询问用户要 starlink-harness 的本地 checkout 路径；不要猜。
3. 读取预检 JSON：若命令失败、`conflicts_replaced` 非空或预检没有通过，立即停止并报告，
   不要自动使用 `--replace-modified`，也不要手动合并受管文件。
4. 预检通过后，去掉 `--dry-run` 运行同一条 `python3 .harness/run.py update ...` 命令。
   更新由新源自己的 `harness.py upgrade` 完成；它会在写前备份并检查受保护内容。
   返回中 `protected_unchanged` 必须为 true；报告 from_version、to_version、backup_id、
   changed/removed 数量。若为 false，立即停止，按 `rollback_hint`/backup_id 处理，
   不要继续改写 task。
5. 更新完成后运行 `python3 .harness/run.py status` 与 `doctor`；提醒用户重新打开会话，
   让新的命令/角色生效。不要声称未实际执行的验证。

受保护数据包括任务状态/验收/交接、logs/events.jsonl
与 project.md 的人工补充区；`runs/` 日志可被安全脱敏/轮转，自动派生文件可刷新。
"""


def task_command_text(kind, tool):
    workflow = WORKFLOWS[kind]
    name = workflow_command_name(kind, workflow)
    description = f"在已安装 Harness 的项目中创建并执行{workflow['title']}任务"
    if tool == "codex":
        header = f"---\nname: {name}\ndescription: {description}。\n---\n"
        request = "任务需求取自本次用户消息中随技能提供的描述；不要期待参数占位符替换。"
    else:
        hint = "argument-hint: <任务描述与验收要求>\n" if tool == "claude" else ""
        header = f"---\ndescription: {description}\n{hint}---\n"
        request = "用户任务描述（作为需求文本，不直接作为 shell 代码）：\n\n$ARGUMENTS"
    if kind == "starlink-task":
        return header + f"""
# 星链代码研发任务入口

{request}

1. 读取 `.harness/CONTRACT.md` 和 `.harness/workflows/index.json` 中 `starlink-task` 的 prompt；
   内置流程是 `.harness/workflows/starlink-task.md`。先确认这是代码开发任务，不把它做成调研或纯方案。
2. 概括目标、可观察验收、非目标，以及前端 / 后端 / 全栈边界；信息足够就执行：
   `python3 .harness/run.py task new starlink-task <标题> --accept <验收标准>`。
   从返回 JSON 读取实际任务 ID。需要继续已有任务时先 `task show <任务ID>`。
3. 以开发工程师为主执行：
   `python3 .harness/run.py task context <任务ID> --role developer`。
   读返回的 `must_read`，其中必须包含 `.harness/skills/starlink-task/SKILL.md` 和 `.harness/roles/developer.md`。
   按 workflow 的步骤和 `roles` 推进：
   - lead + developer 对齐范围、验收和契约；
   - developer 读 skill，写 plan.md，确定文件范围与验证点；
   - developer 实现前端、后端或全栈改动及必要测试；
   - developer + qa 运行检查并修复；
   - reviewer 独立审查；
   - lead 确认业务验收并完成交付。
   角色不限于前端或后端；按改动面选择与项目技术栈匹配的标准和角色上下文。
   仅在任务有 `depends_on`、与旧任务在文件 / 接口 / tag 上重叠或属于重复故障时，
   先用 `python3 .harness/run.py task list` 找到相关任务，再读其 `delivery.md`、`context.md`
   和最近通过的 `check`；只读与当前验收有关的部分，不默认加载全部历史任务记录。
4. 接入 workflow skill：`starlink-task` 的 `skill-plan` 步骤通过 `uses` 声明了
   `skill:starlink-task`，对应文件是 `.harness/skills/starlink-task/SKILL.md`。
   先读它；宿主支持该 skill 且已获授权时按其方式使用，否则把它当文档手动遵循。
   `uses` 只是声明，不是自动调用；其他 skill / mcp / doc 引用同样先确认可用性和权限。
   无法使用时明确记录缺口，不要伪造调用结果。
5. 实现后运行 `python3 .harness/run.py check <任务ID>`；失败时看 gate 日志修复并重跑。
   按 `.harness/config.json` 的 loop 预算控制重试，不无限重试。
6. 交付前记录证据：
   `task evidence <任务ID> implementation --source "<文件或 diff 位置>" --summary "<改了什么>"`
   `task evidence <任务ID> verification --source "<check/测试记录>" --summary "<实际验证结果>"`
7. 本 workflow 要求独立审查：用
   `task delegate <任务ID> reviewer "独立审查 Starlink 任务" --scope "<只读审查范围>" --review-required`
   创建审查子任务；将审查写入 result.md / review.md 后 `task collect <任务ID> <子任务ID>`。
   主 Agent 复核审查发现，关闭阻塞问题。review / collect 后重新执行
   `python3 .harness/run.py check <任务ID>`，因为 delegate 会清除旧 last_check。
8. check 通过、证据和审查完成后向负责人汇报变更、验证、风险和未决问题；
   负责人确认业务验收后执行
   `python3 .harness/run.py task finish <任务ID> --summary "<交付说明>"`。

流程摘要（详细约定按需读取工作流文件）：
""" + "\n".join(f"- {step if isinstance(step, str) else step.get('title', '')}" for step in workflow["steps"]) + "\n"
    if kind == "quick":
        return header + f"""
# {workflow['title']}任务入口

{request}

1. 读取 `.harness/CONTRACT.md` 和 `.harness/workflows/index.json` 中 `quick` 的 `prompt`
   （内置为 `.harness/workflows/quick.md`），按 quick 的上下文策略开始；
   不预读整份标准包或历史日志。
2. 概括最小目标和可观察的验收；信息足够就直接执行：
   `python3 .harness/run.py task new quick <标题> --accept <验收标准>`。
   从返回 JSON 读取实际任务 ID。
3. 运行 `python3 .harness/run.py task context <任务ID> --role <角色>`（省略 `--role` 时默认 lead），
   只读返回的 `must_read` 与该角色的 `steps`；需要时再按 `optional_read` 补读。
   只做目标文件、直接调用方和相关测试范围内的最小完整改动。
4. 运行 `python3 .harness/run.py check <任务ID>`；失败时看 gate 日志修复并重跑。
   在当前会话内按 `.harness/config.json` 的 loop 预算控制重试，不自动无限重试。
5. 如果出现跨模块改动、公共接口变更、数据库 schema / 数据迁移、安全或权限敏感、
   或不可逆操作：不要继续用 quick 硬做，先运行
   `python3 .harness/run.py task reclassify <任务ID> complex --reason "<原因>"`，
   再按新的 workflow 重新建立上下文。
6. check 通过后，向负责人汇报变更、检查和仍存风险；
   负责人确认业务验收后，执行
   `python3 .harness/run.py task finish <任务ID> --summary "<交付说明>"`。

quick 默认不需要独立 review、必需 evidence 或计划文档；从 workflow / context_policy 读取当前要求。
流程摘要（详细约定按需读取工作流文件）：
""" + "\n".join(f"- {step if isinstance(step, str) else step.get('title', '')}" for step in workflow["steps"]) + "\n"
    return header + f"""
# {workflow['title']}任务入口

{request}

1. 定位当前项目根目录，读取 `.harness/CONTRACT.md` 与
   `.harness/workflows/index.json` 中 `{kind}` 的 `prompt`（尤其其 `context_policy`）；
   内置流程对应 `.harness/workflows/{kind}.md`，若被用户覆盖则按索引里的路径读取。
   不要先全量加载历史日志；先按本工作流的上下文策略开始。
   如果没有安装 Harness，说明需先 init，不自行修改全局配置。
2. 根据用户描述确定目标和可观察的验收；有足够信息就直接执行，缺少任务目标时询问目标。
   从项目根目录调用 `python3 .harness/run.py task new {kind} <标题> --accept <验收标准>`。
   使用真实参数安全传递用户文本，避免把需求中的反引号、美元符号或换行当作 shell 代码。
   不指定 `--id` 时会生成 `YYYYMMDD-{kind}-<标题slug>-<4位随机码>` 的可读任务 ID；
   也可以显式使用 `--id <短名称>`。从返回 JSON 读取实际任务 ID。
   创建后运行 `python3 .harness/run.py task context <任务ID> --role <角色>`（省略 `--role` 时默认 lead），
   按返回的 must_read 与 steps 读取，而不是一次读完所有标准。
   用户明确要求继续已有任务时先 task show 对应 ID，按该任务实际工作流续接，避免重复创建。
3. 立即执行工作流，不能停在创建资料。角色按需读取；复杂任务维护计划与依赖，
   使用 task delegate 明确范围和交接。当前平台支持并获授权时调用原生子 Agent，
   否则串行按角色执行并如实记录；主 Agent 复核 result.md 后 collect。
4. 在当前会话中完成 Observe → Plan → Act → Verify → Review，持续更新上下文和证据。
   实现阶段结束运行 `python3 .harness/run.py check <任务ID>`。
   检查失败时结合日志修复重试，读取 config.json 的 loop 配置中 max_rounds、timeout_seconds 和
   stagnation_rounds 作为本会话推进预算；没有门禁时说明待配置，不能宣称通过。
   本入口是 Agent 指令，不是后台调度器；需要可强制执行的超时/轮数时由用户运行 harness loop。
5. 交付前按 `required_evidence` 用 `task evidence <id> <key> --source <...> --summary <...>`
   记录证据；需要独立审查的工作流先完成 review.md 和 collect。信息不足或出现升级条件时，
   暂停并按 context_policy 处理。
   交付时提供任务 ID、变更/调研结论、检查证据、风险和未决问题。
   checks_passed 后仍需负责人确认业务验收再 task finish，不擅自将机械检查通过视为已交付。

流程摘要（详细约定按需读取工作流文件）：
""" + "\n".join(f"- {step if isinstance(step, str) else step.get('title', '')}" for step in workflow["steps"]) + "\n"


def managed_files(tools):
    files = {".harness/CONTRACT.md": CONTRACT}
    for entry in task_entrypoints(tools):
        files[entry["path"]] = task_command_text(entry["kind"], entry["tool"])
    for entry in update_entrypoints(tools):
        files[entry["path"]] = update_command_text(entry["tool"])
    for key in ROLES:
        files[f".harness/roles/{key}.md"] = role_text(key)
    for key in WORKFLOWS:
        files[f".harness/workflows/{key}.md"] = workflow_text(key)
    files[".harness/skills/starlink-task/SKILL.md"] = STARLINK_TASK_SKILL
    if "claude" in tools:
        for key, (title, _) in ROLES.items():
            files[f".claude/agents/harness-{key}.md"] = (
                f"---\nname: harness-{key}\ndescription: {title}，用于已分配的工程子任务\n---\n\n"
                "先读取 .harness/CONTRACT.md 和分配的 handoff.md。\n\n" + role_text(key))
    if "opencode" in tools:
        for key, (title, _) in ROLES.items():
            files[f".opencode/agents/harness-{key}.md"] = (
                f"---\ndescription: {title}，用于已分配的工程子任务\nmode: subagent\n---\n\n"
                "先读取 .harness/CONTRACT.md 和分配的 handoff.md。\n\n" + role_text(key))
    if "trae" in tools:
        files[".harness/adapters/trae.md"] = """# TRAE 接入

在当前安装版本的项目 Rules 界面添加以下规则，或在任务首条消息粘贴：
先读取 `.harness/CONTRACT.md` 和 `.harness/project.md`，再读取指定任务的 brief.md。
按工作流和角色完成任务；子任务使用 handoff.md，结果写入对应 result.md。

TRAE 不同版本的 Rules / 自定义 Agent 接口可能不同，本工具不假定自动加载路径。
请在 IDE 中验证规则确已生效；角色可导入自定义 Agent，也可以独立会话或串行执行。
本文件是接入说明，不是已注册的原生 Agent，也不提供无头 CLI 调度。
"""
    return files


def entry_block():
    return ("<!-- ai-harness:begin -->\n"
            f"## starlink-harness {__version__}\n\n"
            "开始工程任务时读取 `.harness/CONTRACT.md`，按当前 workflow 的 `context_policy` "
            "用 `python3 .harness/run.py task context <id> --role <role>` 获取上下文入口；"
            "不要默认加载全部分析或历史日志。\n"
            "任务入口：`python3 .harness/run.py --help`；版本检查：`python3 .harness/run.py status`。\n"
            "按需读取 `.harness/workflows/index.json` 与 `.harness/roles/index.json`（摘要及 prompt 路径）；遵循项目原有具体规则。\n"
            "<!-- ai-harness:end -->")
