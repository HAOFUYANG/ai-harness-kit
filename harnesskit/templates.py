"""Tool-neutral contracts; native adapters are intentionally small."""
from . import __version__

TOOLS = ("opencode",)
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
    "starlink-task-quick": {
        "title": "Starlink 快速编码", "command": "starlink-task-quick", "mode": "quick",
        "roles": ["lead", "developer", "qa"],
        "steps": [
            {"id": "scope", "title": "对齐目标、验收与范围，定位目标代码、直接调用方和相关测试",
             "description": "核对目标、验收与非目标；信息不足、存在取舍或约束冲突时向用户提问；非交互运行不要调用 question 工具，直接把问题作为回复输出并结束本轮。信息足够时形成实现方案后可直接自主开发，无需等待用户确认。只在有 depends_on、文件/接口重叠或重复故障时再查相关历史任务。",
             "roles": ["lead", "developer"]},
            {"id": "implement", "title": "完成最小完整改动并补充必要测试",
             "description": "按项目既有约定实现最小完整改动，同时维护必要测试与调用方；不做范围外重构。",
             "roles": ["lead", "developer"]},
            {"id": "verify-deliver", "title": "运行检查、修复失败、复核差异并交付",
             "description": "直接运行 check 由 Harness 统一执行项目 gate 并保存证据，不要先手动重复运行同一组 gate；失败时看 gate 日志修复重跑；复核差异并记录残余风险，由负责人确认业务验收。",
             "roles": ["lead", "developer", "qa"]},
        ],
        "deliverables": ["最小完整改动与必要测试", "验证记录", "交付说明"],
        "required_artifacts": ["brief.md", "delivery.md"],
        "context_policy": {
            "strategy": "minimal-just-in-time", "search_scope": "targeted",
            "contract_read": "reference",
            "required_reads": ["验收标准原文", "目标文件、直接调用方与相关测试", "`.harness/project.md` 的项目约定", "brief.md 内嵌的 workflow 步骤与当前角色 prompt"],
            "reference_reads": ["`.harness/CONTRACT.md`（通用工程契约）", "`.harness/config.json`（门禁与 loop 预算）", "`.harness/profile.json`（技术栈与脚本事实）", "当前任务的 `context.md`（续接与记录发现时）", "企业规范索引 `.harness/standards/enterprise-harness/design-rules/README.md`（需要核对团队规范时）", "相关历史任务的 delivery / context / 通过的 check（仅在依赖、重叠或重复故障时）"],
            "deferred_reads": ["企业标准包正文", "全量项目分析", "无关历史任务与历史 run 日志", "roles / workflows 索引与各目录 README"],
            "required_evidence": [],
            "escalate_if": ["跨模块改动", "公共接口变更", "数据库 schema / 数据迁移", "安全或权限敏感", "不可逆操作", "根因不明的复杂缺陷"],
            "standard_packs": [],
        },
    },
    "starlink-task-complex": {
        "title": "Starlink 复杂编码", "command": "starlink-task-complex", "mode": "complex",
        "roles": ["product", "architect", "lead", "frontend", "backend", "developer", "qa", "reviewer", "devops"],
        "steps": [
            {"id": "requirements", "title": "明确目标、验收、范围边界、未知与风险",
             "description": "核对现有行为与接口边界，列出未知、风险和非目标；不把方案设计留到实现阶段补。",
             "roles": ["product", "lead", "architect"]},
            {"id": "architecture", "title": "编写方案、接口/数据契约、里程碑、迁移与回滚策略",
             "description": "读取适用规范，在 plan.md 写清步骤、文件所有权、契约、里程碑、风险、迁移与回滚策略。",
             "roles": ["architect", "lead", "devops"]},
            {"id": "plan-split", "title": "按依赖拆解实现步骤，分配互斥文件范围与阶段验收",
             "description": "在 plan.md 中写明实现顺序、依赖、文件所有权和每阶段验收；不要跳过计划直接实现。",
             "roles": ["lead"]},
            {"id": "plan-confirm", "title": "向用户提交开发方案与计划，等待用户明确确认",
             "description": "进入实现前向用户展示 plan.md 的目标、范围、接口/数据契约、步骤、文件所有权、风险与回滚并请求明确确认；用户确认前不得开始开发，也不得自行记录确认。非交互运行禁止调用 question 工具，直接把方案与确认请求作为回复输出并结束本轮；无法取得确认时停在方案阶段并报告等待确认。确认后用 task approve-plan 记录，方案变更需重新确认。",
             "roles": ["lead", "product"]},
            {"id": "implement", "title": "逐阶段实现前端、后端或全栈改动与测试，更新上下文",
             "description": "仅在 plan.md 已获用户确认（task approve-plan 有效）后按 plan.md 实现，接口、数据、组件、调用方与必要测试（含错误态）一起维护，持续更新 context.md。",
             "roles": ["frontend", "backend", "developer", "lead"]},
            {"id": "verify", "title": "运行检查与回归，修复失败并记录验证证据",
             "description": "直接运行 check 由 Harness 统一执行项目 gate 并保存证据，不要先手动重复运行同一组 gate；记录实际命令与结果，失败回到实现修复，不得跳过检查后宣称通过。",
             "roles": ["developer", "qa", "lead"]},
            {"id": "review", "title": "独立审查并关闭阻塞问题",
             "description": "检查正确性、回归、安全与验收证据，把审查结论写入 context.md 或交付说明并关闭阻塞问题。",
             "roles": ["reviewer"]},
            {"id": "deliver", "title": "负责人确认业务验收并完成交付与回滚说明",
             "description": "核对验收均有实现或测试证据、残余风险与回滚方式，确认最近一次 check 仍有效后执行 finish。",
             "roles": ["lead", "devops"]},
        ],
        "deliverables": ["架构决策与执行计划", "前端 / 后端 / 全栈实现与必要测试", "验证与审查证据", "迁移及回滚说明"],
        "required_artifacts": ["brief.md", "plan.md", "context.md", "delivery.md"],
        "plan_approval": True,
        "context_policy": {
            "strategy": "survey-then-decide", "search_scope": "broad-then-targeted",
            "contract_read": "required",
            "required_reads": ["`.harness/CONTRACT.md` 通用工程契约", "需求边界与验收原文", "`plan.md` 的步骤、接口/数据契约、依赖与文件所有权、风险与回滚", "`standards.must_read` 中当前角色必须遵循的标准", "当前角色参与的 `steps` 与 role prompt（workflow 步骤已内嵌在 brief.md）"],
            "reference_reads": ["`.harness/profile.json`（技术栈与脚本事实）", "`.harness/config.json`（门禁与 loop 预算）", "`context.md` / `progress.json` / handoffs（续接或换人时）", "`standards.optional_read` 中未列必读的规范（按场景）", "相关历史任务的 delivery / context / 通过的 check（仅在依赖、重叠或重复故障时）"],
            "deferred_reads": ["原始 run 日志（排障时只读失败 gate 尾部）", "无关历史任务与无关模块", "整份规范包全文", "与当前角色无关的 workflow / role prompt"],
            "required_evidence": ["requirements", "architecture", "risks", "verification"],
            "escalate_if": [],
            "standard_packs": ["enterprise-harness"],
        },
    },
    "research": {
        "title": "产品调研", "mode": "research", "roles": ["product", "researcher", "architect", "reviewer"],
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
不是事实源。编码任务只有 `starlink-task-quick`（最小按需：只读 `must_read`，信息足够时形成方案后
可直接自主开发，只有遇到不确定或需要取舍时再向用户提问）与 `starlink-task-complex`（先调查边界、
架构、契约和风险并编写 `plan.md`，**必须先获得用户对开发方案的明确确认后才能开始开发**，确认后
用 `task approve-plan` 记录，按 `steps` 分工并独立审查）；产品 / 技术调研用 `research`。quick 出现
升级条件时用 `task reclassify` 切到 complex；信息不足时补读原文并记录假设。
如果收到的消息以 `/starlink-task-quick`、`/starlink-task-complex`、`/harness-research`、
`/harness-update`、`/starlink-init` 开头（例如 `opencode run` 不会展开的斜杠命令），先读取对应
命令文件（项目 `.opencode/commands/<name>.md` 或全局命令目录），把其余文字当作 `$ARGUMENTS`，
严格按其 `task new` → `task context` → `check` → `finish` 流程执行，不要绕过 Harness 任务记录。
项目已有具体规则优先于此通用模板。开始任务前明确目标、范围、可检验的验收和约束。
阅读分层：`must_read` 一定要读；`optional_read` 与 `reference_reads` 只在需要参考时读；
`deferred_reads` 与未列出的文件默认不读。workflow 的步骤与上下文策略在 `task new` 时已内嵌进
`brief.md`，`task context` 不再把单独的 workflow prompt 列为 `must_read`（需要原文时读
`optional_read` 中的 workflow 文件）。通用规范来自 `.harness/standards/`，具体要读哪些由
`task context` 的 `standards.must_read` 给出；`standards.optional_read` 仅作参考。
引用规范时注明文档路径和规则 ID；技术栈不匹配时只借鉴检查方法。

角色与工作流原文分别在 `.harness/roles/` 与 `.harness/workflows/`（自定义定义在 `.harness/custom/`）；
不要用 `project.md` 的人工区替代 `check` 的真实检查证据。

## 执行与上下文
- 快速任务：信息足够、需求明确时形成实现方案后可直接自主开发，无需等待用户确认；遇到需求或约束
  不确定、多个可行方案取舍、高风险或升级条件时先向用户提问/记录假设，不要猜测。非交互运行禁止调用
  question 等交互提问工具，需要提问时直接把问题作为回复输出并结束本轮。
- 复杂任务：先维护 `plan.md`，逐阶段更新 `context.md`；在开始实现前向用户展示开发方案并请求明确
  确认，用户未确认前不得进入实现，也不得伪造确认。非交互运行禁止调用 question 等交互提问工具，
  无法取得确认时应直接把方案与确认请求作为回复输出，停在方案阶段并报告等待确认。
  确认后运行 `python3 .harness/run.py task approve-plan <id> --confirmed-by <确认人/来源>`；若
  `plan.md` 后续变化，原确认失效，需重新请求确认。未确认的复杂任务不能通过 `check`。
- 每个任务位于 `.harness/tasks/<id>/`；读取 brief.md、task.json 和历史证据后继续。
- 按 `context_policy` 阅读；摘要或补读提示不能替代验收原文、失败日志和真实源码。
  quick 不因求快跳过验收/检查；信息不足时停下补读，不要用猜测填空。
- `task context` 省略 `--role` 时默认使用 `lead`（该 workflow 无 `lead` 时用其首个角色），
  并返回该角色参与的 `steps`、自动加载对应角色 prompt；需要换角色时显式传 `--role <角色>`。
- workflow 的 `required_evidence` 必须在 finish 前用
  `python3 .harness/run.py task evidence <id> <key> --source <...> --summary <...>` 记录。
- 任务状态每次变化会自动刷新 `progress.auto.json`；用
  `python3 .harness/run.py task progress <id>` 查看派生进度、过期检查和下一步。
  它是 task.json 的投影，不是验收证据，不要把它当作完成证明。
- Loop：Observe → Plan → Act → Verify → Review。每轮记录假设、动作、证据、下一步。
- checks 通过表示机械检查通过，不等于业务验收；只有人工核验验收与交付物后才能 finish。
- Bug 修复先复现、定位根因；调研保留来源及日期，区分事实、推断和未知。
- 不把测试跳过、进程退出 0 或 Agent 自述作为交付成功的充分证据。
- `.harness/profile.json` 的 `verified` 来自配置/实测；`inferred` / `unknown` 只能当假设。
- 交付前写清改了什么、运行了什么、输出是什么、仍有什么风险；不得篡改 gate、测试、验收标准或配置来使检查通过。
- 更新 Harness 自身用 `/harness-update` 或 `python3 .harness/run.py update ...`；不要手改
  `.harness/tasks` 或受管文件解决冲突。升级后的 `protected_unchanged` 必须为 true。

## 标准与交接
- 通用规范装在各项目的 `.harness/standards/`；先看 `task context` 的 `standards.must_read`，只按当前 workflow / role 选读。
- 引用规范时写文档路径和规则 ID（如 API-001）；技术栈不匹配时只借鉴方法，不照搬实现约束。
- 只修改任务范围内文件；范围外问题写入 `context.md` 或交付说明，不要自行扩大范围。
- 验收标准有歧义或缺少必要信息时先报告，不要用猜测填空。
- `task finish` 前必须由负责人确认业务验收，并把确认人或来源写入 `--confirmed-by`。交互会话中
  由负责人明确确认后填写；非交互 / 自动化运行无法获得人工确认时不要伪造确认，如实填写
  `auto:<模型>` 等标识并在 `--summary` 中说明这是自动化验收、未经人工确认。
- 方案确认与业务验收确认是两个独立门禁：`task approve-plan --confirmed-by` 只表示同意开发方案
  （`plan_approval.confirmed_by`），`task finish --confirmed-by` 表示业务验收确认，二者不得互相替代；
  非交互运行的最后交付仍按上一条填写 `auto:<模型>`。
- 任务中断或换人时用 `task checkpoint <id> --summary ... --next ...` 写结构化进度；
  `task handoff <id> --by <你> --to <接手人> ...` 会追加 `handoffs/H-*.md` 并设置 owner。
- `progress.auto.json` 自动写入 state/next_actions；人工补充的 checkpoint 与它分开保存。
- `progress.json` / `handoffs/` 只是进度，不是通过证明；验证仍以 `check` 的 runs/last_check 为准。

## 角色与引用
- 内置角色在 `.harness/roles/`，内置工作流在 `.harness/workflows/`；用户新增或覆盖的定义在
  `.harness/custom/{roles,workflows}/`。以对应的 `.md` 或 custom `.json` 原文为准。
- 工作流步骤可以用 `uses` 声明 skill、mcp、doc 等引用；这些只是引用声明，不是自动执行。
  宿主工具是否具备该 capability、是否允许调用，仍需按实际环境确认。
- 多角色协作在同一个会话内按 `steps` 顺序推进；需要并行时由调用方自行保证文件所有权互斥，不覆盖他人未提交改动。

## 质量与交付
- 验证命令由项目识别结果（`.harness/profile.json`，Java/Python/Node/前端按项目真实配置探测）生成并写入 `.harness/config.json`，可按项目实际调整；`build` 不在内置工作流中运行，前端项目暂不自动生成单测/E2E 门禁，只做静态检查。`task context` 的 `verification` 列出本次会运行与被跳过的 gate。
- 实现完成后直接运行 `check`，由 `check` 统一执行项目 gate 并保存唯一交付证据；不要先手动重复运行同一组 gate（需要快速定位时可读 `check` 的失败 gate 日志）。
- 不得为通过 check 擅自增删改 `.harness/config.json` 的 gates、测试或验收标准；命令不可用或配置有误时停下报告，而不是绕过验证。
- 只执行受信任的项目命令；配置不是沙箱。不得自动放宽工具权限或绕过审批。
- 每轮有时限、总轮数上限和停滞检查；失败保留证据，阻塞时明确所需输入。
- 未经当前任务授权不部署、不发布、不发送外部消息、不提交密钥。
- 交付说明包含变更、原因、验证、限制和必要的回滚方式。
"""


COMMON_ROLE_GUIDANCE = (
    "用 `task context <id> --role <role>` 查看当前必须读的文件（`optional_read` / `reference_reads` 只在需要时参考）；\n"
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


def workflow_mode(key, workflow=None):
    if workflow and workflow.get("mode"):
        return str(workflow["mode"])
    if key == "starlink-task-quick" or key.endswith("-quick"):
        return "quick"
    if key == "starlink-task-complex" or key.endswith("-complex"):
        return "complex"
    if key == "research":
        return "research"
    return str(key)


def _step_for_text(step, index, mode=None):
    """Render both legacy string steps and structured v0.11 steps."""
    prefix = f"{index}. [{mode}] " if mode else f"{index}. "
    if isinstance(step, str):
        return prefix + step
    title = str(step.get("title") or step.get("name") or "").strip()
    description = str(step.get("description") or "").strip()
    line = prefix + title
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
    mode = workflow_mode(key, workflow)
    steps = "\n".join(_step_for_text(step, i, mode) for i, step in enumerate(workflow["steps"], 1))
    policy = workflow.get("context_policy") or {}
    policy_lines = ""
    if policy:
        policy_lines = (
            "\n## 上下文策略（三级阅读）\n\n"
            f"- 策略：{policy.get('strategy', 'targeted')}；检索范围：{policy.get('search_scope', 'targeted')}\n"
            f"- 一定要读：{'；'.join(policy.get('required_reads') or []) or '当前任务相关材料'}\n"
            f"- 需要参考时再读：{'；'.join(policy.get('reference_reads') or []) or '无'}\n"
            f"- 默认不读：{'；'.join(policy.get('deferred_reads') or []) or '无'}\n"
            f"- `.harness/CONTRACT.md`：{'必读' if policy.get('contract_read', 'required') == 'required' else '需要时参考'}\n"
            f"- finish 前需记录的 evidence key：{', '.join(policy.get('required_evidence') or []) or '无'}\n"
            f"- 升级为 starlink-task-complex 的情况：{'；'.join(policy.get('escalate_if') or []) or '不适用'}\n"
        )
        if policy.get("standard_packs"):
            policy_lines += (
                f"- 标准包：{', '.join(policy['standard_packs'])}；`task context` 会按当前 workflow / role "
                "返回 `standards.must_read`（必读）与 `standards.optional_read`（需要时参考）。\n"
            )
        else:
            policy_lines += "- 标准包：无（不自动注入规范文档；需要核对团队规范时查阅 `.harness/standards/` 索引）。\n"
        check_stages = policy.get("check_stages") or []
        stage_text = ("仅运行 " + ", ".join(check_stages) + " 阶段") if check_stages else "运行项目识别到的全部非 build gate"
        policy_lines += (
            f"- 验证：{stage_text}；build 不参与自动验证，前端暂不自动生成单测/E2E 门禁；"
            "`task context` 的 `verification` 列出本次将运行/跳过的 gate。\n"
        )
        if workflow.get("plan_approval"):
            policy_lines += (
                "- 方案确认：实现前必须完成 `plan.md` 并获得用户明确确认；确认后运行 "
                "`python3 .harness/run.py task approve-plan <id> --confirmed-by <确认人/来源>`；"
                "未确认或方案变更后不得开始实现/通过 check（非交互运行禁止调用 question 工具，"
                "直接把方案与确认请求作为回复输出并结束本轮）。\n"
            )
    skill_line = ""
    if workflow.get("skill_files"):
        skill_line = ("\n## 工作流 Skill\n\n"
                      + "\n".join(f"- `{path}`" for path in workflow["skill_files"])
                      + "\n先读这些文档。`uses` 只是声明，不是自动执行；具体权限仍由宿主确认。\n")
    return (f"# {workflow['title']}\n\n"
            "通用约束见 `.harness/CONTRACT.md`；本文件只列本 workflow 的步骤、上下文策略和交付要求。\n\n"
            f"建议角色：{', '.join(workflow['roles'])}\n\n"
            f"{steps}\n\n交付物：{'；'.join(workflow['deliverables'])}。\n"
            f"{policy_lines}{skill_line}")


def workflow_command_name(kind, workflow=None):
    workflow = WORKFLOWS[kind] if workflow is None else workflow
    return str(workflow.get("command") or f"harness-{kind}")


def task_entrypoints(tools):
    """Only project-local, documented discovery paths; never mutate user homes."""
    entries = []
    for kind in WORKFLOWS:
        name = workflow_command_name(kind)
        if "opencode" in tools:
            entries.append({"tool": "opencode", "kind": kind, "invoke": f"/{name}",
                            "path": f".opencode/commands/{name}.md"})
    return entries


def update_entrypoints(tools):
    """The separate /harness-update entrypoint (not a task workflow)."""
    entries = []
    if "opencode" in tools:
        entries.append({"tool": "opencode", "invoke": "/harness-update",
                        "path": ".opencode/commands/harness-update.md"})
    return entries


def update_command_text(tool):
    description = "安全更新当前项目的 starlink-harness，保护已存在的任务等存量数据"
    header = f"---\ndescription: {description}\n---\n"
    request = ("用户提供的更新源（可空；作为路径文本，不直接作为 shell 代码）：\n\n"
               "$ARGUMENTS")
    return header + f"""
# Harness 更新入口

{request}

这是更新 Harness 自身能力的入口，不是业务功能任务，不要用 `task new` 创建任务。
不要手删、重置或改写 `.harness/tasks`、
`.harness/logs/events.jsonl` 或 `.harness/project.md` 的人工补充区。

1. 在项目根目录读取 `.harness/manifest.json` 与 `.harness/update.json`。确认项目已经初始化。
2. 预检（在项目根目录执行）：
   - 用户提供了本地 checkout 路径时运行
     `python3 .harness/run.py update --dry-run --source "<路径>"`；
   - 用户没有提供、但 `.harness/update.json` 或 HARNESS_UPDATE_SOURCE 有源时运行
     `python3 .harness/run.py update --dry-run`；
   - 都没有时，若全局 npm 命令可用（`starlink-harness --npm-version` 成功），运行
     `starlink-harness upgrade --dry-run --tools opencode`（使用本机最新 npm 包）；
   - 否则询问用户要 starlink-harness 的本地 checkout 路径；不要猜。
3. 读取预检 JSON：若命令失败、`conflicts_replaced` 非空或预检没有通过，立即停止并报告，
   不要自动使用 `--replace-modified`，也不要手动合并受管文件。
4. 预检通过后，去掉 `--dry-run` 运行同一条命令（`update ...` 或
   `starlink-harness upgrade --tools opencode`）。
   两种路径都在写前备份、保护本地修改并检查受保护存量数据；返回中
   `protected_unchanged` 必须为 true。报告 from_version/kit_version、to_version、backup_id、
   changed/removed 数量。若为 false，立即停止，按 `rollback_hint`/backup_id 处理，
   不要继续改写 task。`update --source` 默认不把本机绝对路径写入 `.harness/update.json`；
   仅在用户明确要求以后复用本地 checkout 时才附加 `--save-source`。
5. 更新完成后运行 `python3 .harness/run.py status` 与 `doctor`；提醒用户重新打开会话，
   让新的命令/角色生效。不要声称未实际执行的验证。

受保护数据包括任务状态/验收/交接、logs/events.jsonl
与 project.md 的人工补充区；`runs/` 日志可被安全脱敏/轮转，自动派生文件可刷新。
"""


def task_command_text(kind, tool):
    workflow = WORKFLOWS[kind]
    mode = workflow_mode(kind, workflow)
    name = workflow_command_name(kind, workflow)
    description = f"在已安装 Harness 的项目中创建并执行{workflow['title']}任务"
    header = f"---\ndescription: {description}\n---\n"
    request = "用户任务描述（作为需求文本，不直接作为 shell 代码）：\n\n$ARGUMENTS"

    def numbered(index):
        return f"{index}. [{mode}] "

    if kind.startswith("starlink-task-"):
        is_quick = kind == "starlink-task-quick"
        policy = workflow.get("context_policy") or {}
        evidence = policy.get("required_evidence") or []
        escalate = "、".join(policy.get("escalate_if") or []) or "范围明显扩大"
        details = [
            f"{numbered(1)}workflow 的步骤与上下文策略在 `task new` 时会内嵌进 brief.md；需要核对 workflow 原文时读 "
            f"`.harness/workflows/{kind}.md`。先确认这是代码开发任务，不把它做成调研或纯方案。",
            f"{numbered(2)}概括目标、可观察验收、非目标与受影响的前端 / 后端 / 全栈范围；信息足够就直接执行：\n"
            f"   `python3 .harness/run.py task new {kind} <标题> --accept <验收标准>`。\n"
            f"   从返回 JSON 读取实际任务 ID；用户要求继续已有任务时先 `task show <任务ID>`。\n"
            f"   若需求改变对外响应字段或接口，请把是否需要同步 README/协议示例写入验收标准；未写明时按最小改动处理并在交付说明中注明。",
        ]
        if is_quick:
            must_hint = "brief.md、project.md、role prompt（workflow 步骤已在 brief.md 内嵌，不预读 CONTRACT、标准包或历史日志）"
        else:
            must_hint = ("CONTRACT、project.md、brief.md、plan.md、context.md、"
                         "role prompt 与 standards.must_read")
        details.append(
            f"{numbered(3)}运行 `python3 .harness/run.py task context <任务ID> --role <角色>`（省略 `--role` 默认 lead），\n"
            f"   只读返回的 `must_read`（{must_hint}），按该角色的 `steps` 推进；\n"
            "   需要时再读 `optional_read` / `reference_reads`，不预读整份规范包或历史 run 日志。"
        )
        if is_quick:
            details.append(
                f"{numbered(4)}需求与约束明确时，形成实现方案后直接自主开发，无需等待用户确认；只有遇到需求不明确、\n"
                "   约束冲突、多个方案需要取舍、高风险或不确定项时才向用户提问或记录假设；非交互运行禁止调用\n"
                "   question 等交互提问工具，需要提问时直接把问题作为回复输出并结束本轮。\n"
                "   只做目标文件、直接调用方和相关测试范围内的最小完整改动与必要测试；\n"
                "   完成后直接运行 `python3 .harness/run.py check <任务ID>`（命令由项目识别与 config 决定，build 不运行，\n"
                "   前端暂不自动生成单测/E2E；运行前可看 `task context` 的 `verification`）；不要先手动重复运行同一组 gate，\n"
                "   失败时看 gate 日志修复并重跑，按 `.harness/config.json` 的 loop 预算控制重试，不自动无限重试。"
            )
            details.append(
                f"{numbered(5)}如果出现{escalate}：不要继续用 quick 硬做，先运行\n"
                "   `python3 .harness/run.py task reclassify <任务ID> starlink-task-complex --reason \"<原因>\"`，\n"
                "   再按新 workflow 建立方案并等待用户确认后再继续。"
            )
        else:
            details.append(
                f"{numbered(4)}先只完成 requirements / architecture / plan-split：把开发方案写入 `plan.md`\n"
                "   （目标与范围、接口/数据契约、文件所有权、实现步骤、验证方式、风险与回滚）。\n"
                "   在开始实现前向用户展示方案并请求明确确认；用户未明确确认前不得进入实现，\n"
                "   也不得自行调用 `approve-plan` 或伪造确认；非交互运行禁止调用 question 等交互提问工具，\n"
                "   直接把方案与确认请求作为回复输出并结束本轮，无法取得确认时停在方案阶段并报告等待确认。"
            )
            details.append(
                f"{numbered(5)}用户明确确认后运行 `python3 .harness/run.py task approve-plan <任务ID> --confirmed-by \"<确认人/来源>\"`\n"
                "   （可附 `--summary \"<确认结论>\"`）记录方案确认；若之后修改 `plan.md`，原确认失效，需重新请求用户确认。"
            )
            details.append(
                f"{numbered(6)}确认有效后按 `plan.md` 推进各阶段并持续更新 `context.md`；按步骤列出的角色依次完成实现、验证与审查，\n"
                "   同时维护必要测试、错误态、接口/数据契约与调用方；不把问题留给下游角色。"
            )
            details.append(
                f"{numbered(7)}实现后直接运行 `python3 .harness/run.py check <任务ID>`（命令由项目识别与 config 决定，build 不运行，\n"
                "   前端暂不自动生成单测/E2E；运行前可看 `task context` 的 `verification`）；不要先手动重复运行同一组 gate，\n"
                "   失败时结合 gate 日志修复并重跑，按 `.harness/config.json` 的 loop 预算控制重试，不自动无限重试。"
            )
            if evidence:
                lines = "\n".join(
                    f"   `task evidence <任务ID> {key} --source \"<来源>\" --summary \"<摘要>\"`"
                    for key in evidence
                )
                details.append(f"{numbered(8)}交付前用 `task evidence` 记录必需证据：\n" + lines)
        closing_index = 6 if is_quick else (9 if evidence else 8)
        details.append(
            f"{numbered(closing_index)}check 通过后向负责人汇报变更、检查和仍存风险；负责人确认业务验收后执行\n"
            "   `python3 .harness/run.py task finish <任务ID> --summary \"<交付说明>\" --confirmed-by \"<确认人/来源>\"`。\n"
            "   交互会话由负责人确认后填写负责人标识；非交互运行无法取得人工确认时不要伪造，\n"
            "   如实填写 `auto:<模型>` 并在 summary 中说明未经人工确认。\n"
            "   注意：方案确认（`plan_approval.confirmed_by`）不等于业务验收确认，二者不得互相替代；\n"
            "   即使方案已获确认，非交互运行的最终交付仍必须填写 `auto:<模型>`。"
        )
        return header + f"""
# {workflow['title']}任务入口

{request}

""" + "\n".join(details) + """

流程摘要（详细约定按需读取工作流文件）：
""" + "\n".join(f"- {step if isinstance(step, str) else step.get('title', '')}" for step in workflow["steps"]) + "\n"
    return header + f"""
# {workflow['title']}任务入口

{request}

{numbered(1)}定位当前项目根目录，读取 workflow 的 prompt：`.harness/workflows/{kind}.md`
   （自定义 workflow 读取 `.harness/custom/workflows/{kind}.json`）；
   同时按该 workflow 的 `context_policy` 开始。不要先全量加载历史日志。
   如果没有安装 Harness，说明需先 init，不自行修改全局配置。
{numbered(2)}根据用户描述确定目标和可观察的验收；有足够信息就直接执行，缺少任务目标时询问目标。
   从项目根目录调用 `python3 .harness/run.py task new {kind} <标题> --accept <验收标准>`。
   使用真实参数安全传递用户文本，避免把需求中的反引号、美元符号或换行当作 shell 代码。
   不指定 `--id` 时按当前 Git 分支生成 `<分支>/<序号>-<UTC时间>-<标题简称>` 的任务 ID
   （无 Git 或 detached HEAD 用 `default`）；也可以显式使用 `--id <短名称>`（位于任务根目录）。
   从返回 JSON 读取实际任务 ID。
   创建后运行 `python3 .harness/run.py task context <任务ID> --role <角色>`（省略 `--role` 时默认 lead），
   按返回的 must_read 与 steps 读取，而不是一次读完所有标准。
   用户明确要求继续已有任务时先 task show 对应 ID，按该任务实际工作流续接，避免重复创建。
{numbered(3)}立即执行工作流，不能停在创建资料。角色按需读取；复杂任务维护计划并持续更新 context.md，
   多角色按 steps 顺序推进，需要并行时自行保证文件所有权互斥。
{numbered(4)}在当前会话中完成 Observe → Plan → Act → Verify → Review，持续更新上下文和证据。
   实现阶段结束运行 `python3 .harness/run.py check <任务ID>`。
   检查失败时结合日志修复重试，读取 config.json 的 loop 配置中 max_rounds、timeout_seconds 和
   stagnation_rounds 作为本会话推进预算；没有门禁时说明待配置，不能宣称通过。
   本入口是 Agent 指令，不是后台调度器；需要可强制执行的超时/轮数时由用户运行 harness loop。
{numbered(5)}交付前按 `required_evidence` 用 `task evidence <id> <key> --source <...> --summary <...>`
   记录证据。信息不足或出现升级条件时，暂停并按 context_policy 处理。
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
    return files


def entry_block():
    return ("<!-- ai-harness:begin -->\n"
            f"## starlink-harness {__version__}\n\n"
            "按当前 workflow 的 `context_policy` 用 `python3 .harness/run.py task context <id> --role <role>` 获取上下文入口："
            "`must_read` 必读，`optional_read` / `reference_reads` 需要时参考，`deferred_reads` 默认不读；"
            "不要默认加载全部分析或历史日志。\n"
            "消息以 `/starlink-task-quick`、`/starlink-task-complex`、`/harness-research`、`/harness-update`、"
            "`/starlink-init` 开头时（如 `opencode run` 未展开的斜杠命令），先读取对应命令文件 "
            "`.opencode/commands/<name>.md`，把其余文字当作 `$ARGUMENTS` 并严格按其流程执行。\n"
            "验证范围看 `task context` 的 `verification`；gate 由项目识别与 `.harness/config.json` 决定，`build` 不自动运行。\n"
            "quick 在需求明确时形成方案后可直接自主开发（不确定再向用户提问）；complex 必须先完成 `plan.md`，"
            "向用户展示方案并取得明确确认（`task approve-plan`）后才能开始开发，未确认任务不能通过 check；"
            "非交互运行禁止调用 question 等交互提问工具；实现后直接运行 `check`，不要重复手动执行同一组 gate；"
            "方案确认不等于业务验收确认，非交互运行的 `finish --confirmed-by` 一律填写 `auto:<模型>`。\n"
            "任务入口：`python3 .harness/run.py --help`；版本检查：`python3 .harness/run.py status`。\n"
            "需要时再查 `.harness/workflows/<id>.md` 与 `.harness/roles/<role>.md`；遵循项目原有具体规则。\n"
            "<!-- ai-harness:end -->")
