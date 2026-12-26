# starlink-harness

面向 OpenCode 的项目研发工程工具。通过一套轻量 Harness（上下文、规则、角色、工作流、验收门禁）和有界 Loop（执行、验证、反馈、再执行），让新项目和存量项目获得可续接、可审查的交付流程。

当前版本 **1.6.0（正式版）**，Python **3.10+**，运行时只使用标准库，无需 API Key 或安装第三方 Python 依赖。AI 模型与 CLI 由项目自行配置。

## 核心能力

- **三种任务入口**：`starlink-task-quick`（快速编码，只读最小必需上下文）、`starlink-task-complex`（复杂场景编码，先调查后决策）、`research`（一手来源调研）。
- **按 workflow 路由上下文，三级阅读**：每个 workflow 带 `context_policy`，步骤绑定 `roles`；`task context <id> --role <role>` 只返回该角色参与的 `steps` 与 `must_read`（必须读）、`optional_read` / `reference_reads`（需要时参考）、`deferred_reads`（默认不读）索引（省略 `--role` 默认 `lead`），不把全量分析或历史日志塞进上下文。
- **证据优先的交付闭环**：`check` 运行真实门禁并计算源码指纹；`task evidence` 记录必需证据；`finish` 校验检查时效、证据与验收，检查后任何改动都会让旧 check 失效。Harness 自身受管文件（命令、角色、规范与 AGENTS 受管块）不计入指纹，升级不会让已通过的 check 失效。
- **多生态验证识别**：按当前真实项目探测验证命令（前端/Node 后端从 `package.json` scripts，Java 从 Maven/Gradle wrapper 与插件，Python 从 `pyproject.toml` / `requirements` / pytest / ruff / mypy / pyright / uv / poetry 等）并生成带 `stage` / `cwd` 的候选 gate。`build` 不参与自动验证；前端项目只做静态检查（typecheck/lint/style/format），暂不自动生成单测/E2E。quick 与 complex 运行同一组项目识别出的门禁，`task context.verification` 与 `check --dry-run` 可预览，`check.json` 记录 `skipped_gates`。
- **有界 Loop**：`loop` 按 `max_rounds` / `timeout_seconds` / `stagnation_rounds` 执行 worker → 门禁 → 反馈，只回灌失败 gate 的日志尾部（每条 2000 字符、总预算 6000）。
- **可续接的任务状态**：任务、交接、检查证据和交付说明持久化在 `.harness/tasks/<分支>/<序号>-<时间>-<简称>/`（如 `feat/login/01-20261226T101500-修复登录跳转`），run 使用可读目录名；旧任务目录与显式 `--id` 仍兼容。
- **分层与自定义**：受管文件区分 `core` / `default`，用户层 `.harness/custom/{roles,workflows,standards}/` 升级不覆盖；工作流 step 的 `uses` 只是能力引用声明，不会自动执行。
- **标准包**：企业规范以纯 Markdown 装在 `.harness/standards/`，由 `standards_catalog.json` 按 workflow / role 路由；项目可新增自定义规范包。
- **安全升级与恢复**：`/harness-update` 预检前后校验 `protected_snapshot`（任务状态、事件、project.md 人工补充区）；所有受管改动先写备份，可 `restore` 且恢复本身可撤销。
- **日志脱敏与纯文本归档**：门禁日志、提示词、check / worker 记录写入时自动脱敏；旧 run 原样归档到 `.harness/logs/archive/`，不生成压缩包。
- **OpenCode 集成**：npm 全局安装后提供 `/starlink-init` 命令和只读 `HARNESS` 状态侧边栏（也可用 `/harness-status` 查看）。

完整变更见 [CHANGELOG.md](CHANGELOG.md)，设计取舍与开发记录见 [development/](development/README.md)。

## npm 全局安装（OpenCode `/starlink-init`）

前提：Node.js 18+、Python 3.10+。npm 包名为 `starlink-harness`。

```bash
npm install -g starlink-harness

cd /path/to/business-project
opencode
```

在 OpenCode 会话中输入 `/starlink-init`，即可把 Harness 初始化到当前项目。
npm 的 `postinstall` 会在 `~/.config/opencode/commands/starlink-init.md` 写入全局命令；
如果没写入，运行 `starlink-harness install-opencode-command`。
npm 12+ 默认会拦截未声明的 `postinstall`（`install-scripts ... blocked`），此时可用
`npm install -g starlink-harness --allow-scripts=starlink-harness` 重装，或手动运行上面的命令。
安装完成后如 `starlink-harness --version` 仍显示旧版本，可能是 npm 缓存了旧 packument，
运行 `npm install -g starlink-harness@latest --prefer-online` 或清理 npm 缓存后复核。
初始化后的任务入口由 `.opencode/commands/` 提供。

`postinstall` 还会把本包的安装目录加入 OpenCode 的全局 TUI 插件配置（因此本地
tarball 安装也能加载），重启后在
Harness 项目显示只读的 `HARNESS` 状态侧边栏：当前任务、workflow、check 是否过期、
待补证据和 session 上下文用量。也可以只用键盘输入 `/harness-status`
查看相同状态。它不读 OpenCode 的 sqlite / auth 文件，不调用 git / 网络 / shell，
只读取当前目录的 `.harness/` 和宿主已有 API。

不需要 TUI 时：

```bash
STARLINK_NO_TUI=1 npm install -g starlink-harness
starlink-harness uninstall-opencode-tui
```

### 更新到已有项目

升级 npm 包后不会自动改动各业务项目的 `.harness`，需要在项目目录显式升级：

```bash
npm install -g starlink-harness@latest
cd /path/to/business-project
starlink-harness upgrade --tools opencode --dry-run
starlink-harness upgrade --tools opencode
```

升级前先写 `.harness/backups/<backup_id>.json`；未修改的旧受管文件会被清理，
本地修改会阻止升级（不会自动覆盖），`config.json`、`project.md` 人工补充区、
`.harness/tasks/`、`events.jsonl` 与 `.harness/custom/` 会保留。
如需回滚：`python3 .harness/run.py restore <backup_id>`。

卸载前先清理全局命令和 TUI 配置，再卸载包：

```bash
starlink-harness uninstall-opencode
npm uninstall -g starlink-harness
```

更完整的参数、目录定位、卸载和已初始化项目的升级方式见
[docs/installation.md](docs/installation.md)。

## 目录边界

- `harnesskit/`、`harness.py`、`install.sh`、`pyproject.toml`：用户安装和运行 Harness 的代码。
- `docs/`：只放用户使用说明。
- `development/`：只放 Harness 维护者自用的开发记录、验证、报告和历史归档，不安装到业务项目。
- `standards/`：供用户项目引用的规范包。
- `.harness/`：本仓库自身运行 Harness 的状态。

## 给存量项目快速建立能力

在业务项目目录中，一键安装 [HAOFUYANG/starlink-harness](https://github.com/HAOFUYANG/starlink-harness) 的固定版本：

```bash
curl -fsSL https://raw.githubusercontent.com/HAOFUYANG/starlink-harness/v1.6.0/install.sh | sh
```

脚本默认获取固定版本，自动执行 init 或 upgrade，安装项目规则、OpenCode 命令和独立运行时；无需 sudo 或 pip。需要 Python 3.10+ 和 Git。安装源已预设为远程仓库，也可通过 `--repo` 显式选择其他 Git 仓库。

支持 `--version 0.3.1`、`--ref <commit>`、`--project DIR`、`--tools opencode` 与 `--dry-run`；项目 status 可查看来源仓库、ref 和实际 commit。完整参数及发布步骤见 [一键安装说明](docs/installation.md)。

已下载源码时，在本仓库执行，目标可以是已有 Git 项目，也可以是普通目录：

```bash
# 先查看将写入哪些文件，不修改项目
python3 harness.py --project /path/to/project init --dry-run

# 当前仅支持 OpenCode
python3 harness.py --project /path/to/project init
```

安装只新增 `.harness/` 和 OpenCode 入口。已有 `AGENTS.md` 保留原有文本，追加受管标记区块；旧版生成的 `CLAUDE.md` 受管块会在升级时移除（保留项目自有文本）。同名角色文件或受管区块存在冲突时，整个操作会在写入前停止。不会自动安装 AI CLI、猜测项目测试命令或修改工具权限。

init 完成后，进入目标项目重新启动 CLI 会话，即可用安装的入口开始任务：

| 任务 | OpenCode |
| --- | --- |
| Starlink 快速编码 | `/starlink-task-quick 给列表增加搜索` |
| Starlink 复杂编码 | `/starlink-task-complex 重构订单状态机` |
| 产品调研 | `/harness-research 调研知识库产品` |

编码场景只有两个工作流：

- **`starlink-task-quick`（快速编码）**：`scope → implement → verify-deliver`，
  只要读「必须读」的少量文件（验收原文、`project.md`、brief 与角色 prompt；workflow 步骤已内嵌在 brief），
  `CONTRACT.md`、标准规范、历史交付都只在需要时参考；不要求 `plan.md` 或 required evidence。
  需求与约束明确时，形成实现方案后**直接自主开发，无需等待用户确认**；只有需求不明确、约束冲突、
  多个方案需要取舍或高风险不确定时才向用户提问。
  出现升级条件（跨模块、公共接口/数据迁移、安全权限、根因不明的复杂缺陷等）时执行
  `task reclassify <id> starlink-task-complex`（切换后需先补方案并取得用户确认）。
- **`starlink-task-complex`（复杂编码）**：`requirements → architecture → plan-split → plan-confirm → implement → verify → review → deliver`，
  必读 `CONTRACT.md`、`plan.md` 和当前角色的规范必需项；流程要求
  `requirements` / `architecture` / `risks` / `verification` 证据，并由 `review` 步骤完成审查。
  **必须先完成开发方案 `plan.md`，向用户展示并取得明确确认后才能继续开发**：确认后运行
  `task approve-plan <id> --confirmed-by "<确认人/来源>"`；未确认、`plan.md` 仍为模板或方案变更后
  确认失效时，`check` / `loop` 拒绝执行；非交互运行无法取得确认时停在方案阶段并报告等待确认。

两个编码工作流都按三级阅读组织上下文：`must_read` 必须读，`optional_read` / `reference_reads` 需要时参考，
`deferred_reads` 默认不读。历史任务不默认读取；有 `depends_on`、文件 / 接口重叠或重复故障时，先 `task list`，再读相关任务的 `delivery.md`、`context.md` 和最近通过的 `check`。

这些指令输入到 **Agent 会话**，不是系统 shell。Agent 会创建任务并立即执行工作流，无需提前手工 task new；用户没有提供任务目标时会先询问目标。已有任务可在描述中明确“继续任务 ID”。命令是指令模板，执行仍遵循当前工具授权；检查通过后由负责人确认业务验收。

OpenCode 使用 `.opencode/commands/*.md`：编码入口是 `starlink-task-quick.md` / `starlink-task-complex.md`，调研与更新是 `harness-research.md` / `harness-update.md`。当前版本只支持 OpenCode；不再生成 `.claude/`、`.agents/skills/`、`.opencode/agents/` 或 TRAE 适配文件，升级时会清理旧版未修改的对应文件。

> 注意：`opencode run "/starlink-task-quick …"` 这类非交互调用不会展开项目 slash command，消息会原样发给模型。自动化调用请使用 TUI、`opencode api` 的 `session.command`（`name: starlink-task-quick`），或按命令文件展开 `$ARGUMENTS` 后作为 prompt 传入。`AGENTS.md` 受管块与 `CONTRACT.md` 也已要求模型在收到未展开的 `/starlink-task-*` 指令时先读取对应命令文件并按其流程执行。
> `task finish` 推荐带 `--confirmed-by "<确认人/来源>"` 记录业务验收确认；非交互/自动化运行无法取得人工确认时如实填写 `auto:<模型>` 并在 summary 说明，不要伪造人工确认。

已初始化的 0.1.0 项目执行新版 `harness.py --project /path/to/project upgrade` 即可补装入口；不要用项目中的旧 runtime 期待获取新版本。`doctor` 的 task_entrypoints 会列出具体命令与安装状态。入口文件与角色文件一样受哈希检测、冲突保护和备份恢复管理。

也可以用脚本显式创建任务。在**目标项目**中运行：

```bash
python3 .harness/run.py status
python3 .harness/run.py doctor
python3 .harness/run.py task new starlink-task-quick "为列表增加筛选" --id filter \
  --accept "筛选结果符合输入条件，清空后恢复全部结果"
```

不指定 `--id` 时，任务 ID 会按当前 Git 分支生成成 `feat/login/01-20261226T101500-修复登录跳转` 这种格式（序号按分支递增，时间为 UTC；无 Git 或 detached HEAD 时使用 `default` 分支目录）；也可以显式使用 `--id filter`（位于任务根目录）。旧任务目录保留原名，不会自动迁移。

把这段话交给当前 coding agent：

> 读取 `.harness/CONTRACT.md`、`.harness/project.md` 和 `.harness/tasks/filter/brief.md`，调查项目现状，完成任务并验证。按需使用角色协助，将发现和续接信息写入 context.md。交付前运行质量门禁并核验验收标准。

首次接入请填写 `.harness/project.md`，检查 `.harness/config.json` 中由项目识别自动生成的验证命令，并按项目实际补充/调整。缺少可运行门禁时，工具会拒绝将检查判为通过（除非显式设置 `gates_policy.allow_empty`）。

也支持安装为命令：`python3 -m pip install /path/to/starlink-harness`，随后使用 `starlink-harness --project /path/to/project status`。无需 pip 时，始终可用 `python3 /path/to/starlink-harness/harness.py ...`。

## OpenCode 适配与角色协作

| 工具 | 安装的入口 | 角色使用方式 |
| --- | --- | --- |
| OpenCode | `AGENTS.md` 受管入口块、`.opencode/commands/*.md` | 角色定义在 `.harness/roles/*.md`，由当前会话按 workflow 的 `steps` 依次执行 |

十种角色：研发负责人、产品经理、调研、架构、前端、后端、开发工程师、测试、代码审查、交付运维。

本工具只维护任务状态、角色契约和工作流步骤，不生成 agent 适配文件，也不提供子任务 / 子 Agent 调度；多角色协作在同一个会话按 `steps` 顺序推进。任务中断或换人时仍可用 `task checkpoint` / `task handoff` 记录结构化进度与交接（`handoffs/H-*.md`）。

## 三种任务入口

| 类型 | 场景 | 工作流重点 | 阅读策略 |
| --- | --- | --- | --- |
| `starlink-task-quick` | 小功能、单模块修复、快速交付 | 对齐范围 → 实现 → 验证交付 | 只读最小必需文件；其余需要时再查；不读标准包正文、历史与日志 |
| `starlink-task-complex` | 跨模块、长周期、复杂场景 | 需求 → 架构 → 计划拆解 → 分角色实现 → 验证 → 独立审查 → 交付 | 必读 CONTRACT、plan、角色规范必需项；其余参考；标准包按角色按需展开 |
| `research` | 产品、竞品、技术调研 | 决策问题 → 一手来源 → 事实/推断 → 对比与建议 | 必读任务目标与调研模板；来源按问题定向查阅 |

升级时历史任务仍可按旧 workflow id 继续查看和交付（`quick` / `bugfix` / `starlink-task` 视作 `starlink-task-quick`，`complex` 视作 `starlink-task-complex`，`task context` 会返回 `legacy_from`），但新建任务只接受新的三个 id。

```bash
python3 .harness/run.py task new starlink-task-quick "修复重复扣款" --id payment --accept "重复请求只扣款一次"
python3 .harness/run.py task new starlink-task-complex "重构订单状态机" --id orders --accept "历史订单保持兼容"
python3 .harness/run.py task new research "调研知识库产品" --id kb --accept "提供带日期与来源的比较和建议"
python3 .harness/run.py task list
python3 .harness/run.py task show orders
```

每个任务持久化 `brief.md`、`context.md`、`task.json` 和运行日志；只有 `starlink-task-complex` 会额外生成必读的 `plan.md`。换会话后读取同一目录即可继续。调研任务也需要为交付物配置可执行检查；来源真实性、建议质量仍由负责人核验。

## 质量门禁与 Loop

`init` / `analyze` 会根据当前真实项目生成候选门禁（写入 `.harness/profile.json`，首次安装同时写入 `.harness/config.json`）：

- **前端项目**：仅探测静态检查 `typecheck` / `lint` / `style` / `format`（来自 scripts，排除 `--fix` / `--write` / `--watch`）；暂不自动生成单测、E2E 与 build。
- **Node 后端 / 全栈**：按 scripts 探测 `typecheck` / `lint` / `style` / `format` / `test` / `integration` / `e2e`（e2e 需声明 playwright/cypress）；裸 vitest 自动补 `--run`。
- **Java**：使用项目 wrapper（`./mvnw` / `./gradlew`，Windows 用 `.cmd` / `.bat`），Maven 生成 `test-compile`、声明的 checkstyle/spotless/failsafe 插件；Gradle 生成 `testClasses`、声明的 spotless/checkstyle 与 `integrationTest`；仅存在测试源码时才生成 `test`。
- **Python**：按 `uv.lock`/`[tool.uv]` → `uv run`、`poetry.lock`/`[tool.poetry]` → `poetry run`、`.venv` 或系统 `python3` 选择运行器；探测 `compileall`、ruff（含 format 仅当项目配置/脚本声明）、mypy/pyright、pytest 或 unittest discover。
- **`build` 不参与自动验证**：自动候选不生成 build；内置 quick / complex 也会跳过手写配置中的 `stage: build` gate，并在 `check.json.skipped_gates` 标明。Go/Rust 目前只识别技术栈，需要手动配置 gate。

`task context` 的 `verification` 会列出本次将运行与被跳过的 gate 及命令可用性；`check --dry-run` 可只预览计划。每条命令使用 **argv 数组**，`cwd` 默认项目根目录（可指向项目内子目录），`stage` 决定排序与选择：

```json
{
  "schema_version": 1,
  "gates": [
    {"name": "typecheck", "argv": ["npm", "run", "type-check"], "stage": "typecheck", "timeout_seconds": 180},
    {"name": "test", "argv": ["npm", "run", "test", "--", "--run"], "stage": "test", "timeout_seconds": 300},
    {"name": "lint", "argv": ["uv", "run", "ruff", "check", "."], "stage": "lint", "cwd": ".", "produces": [".ruff_cache"]}
  ],
  "loop": {"max_rounds": 5, "timeout_seconds": 300, "stagnation_rounds": 2}
}
```

以上命令只是格式示例，请以项目真实验证命令为准。`stage` 可取 `compile` / `typecheck` / `lint` / `style` / `format` / `test` / `integration` / `e2e` / `generic` / `build`（缺省 `generic`，向后兼容旧配置）；`build` 在内置 workflow 中不运行。自定义 workflow 可用 `context_policy.check_stages`（非空且不能含 `build`）进一步限制；内置 quick 与 complex 对同一项目运行同一组非 build gate。升级时若旧 `config.gates` 仍与旧自动候选一致会自动迁移为新候选；用户改过的配置保持不动，`doctor` 给出提示，可用 `upgrade --refresh-gates` 显式重建候选。

没有任何可运行 gate 时 `check` / `loop` 会报错；确实无需自动验证的项目可在 config 中显式设置 `"gates_policy": {"allow_empty": true}`，`check.json` 与 `delivery.md` 会如实记录。门禁子进程默认注入 `PYTHONDONTWRITEBYTECODE=1`、`NO_COLOR=1`、`CI=1`；命令不可用时结果会带 `unavailable: true` 与明确错误，不会误导为代码失败。Windows 上按实际执行文件使用 `npm.cmd` 或 `python`；需要 shell 内建命令时必须显式指定 shell argv，自行承担其命令解释行为。

手动验证与交付：

```bash
python3 .harness/run.py check filter --dry-run   # 预览本次将运行/跳过的 gate
python3 .harness/run.py check filter
# 人工核验业务验收与交付物后：
python3 .harness/run.py task finish filter --summary "筛选交互已完成；相关测试和静态检查通过，已核验清空及空结果行为"
```

循环模式接受任意兼容 worker，提示词通过 stdin 传入，同时支持 `{prompt}` 绝对文件路径和 `{task}` ID 占位符：

```bash
python3 .harness/run.py loop filter \
  --worker '["python3", "scripts/agent_worker.py", "{prompt}"]' \
  --rounds 5 --timeout 300
```

如果 OpenCode 已安装、登录并配置好权限，可以直接传入它的命令，无需桥接脚本：

```bash
# OpenCode：指示它读取本轮提示词文件
python3 .harness/run.py loop filter --worker '["opencode", "run", "读取 {prompt}，按其中工程任务完成一轮工作"]'
```

命令格式依据 [OpenCode CLI](https://opencode.ai/docs/cli/)。请用已安装版本的帮助核对支持情况；本仓库测试不实际调用付费模型。需要定制模型、远程执行或结果转换时，才使用项目自己的 `agent_worker.py` 桥接脚本。工具未获得所需权限时应先按工具流程配置授权，本工具不添加跳过审批参数。接口和不调用模型的可运行示例见 [Loop 使用说明](docs/loop.md)。

每轮执行 `worker → 可运行门禁（跳过 build） → 记录证据 → 反馈下轮`。检查通过后状态为 `checks_passed`，仍需 `task finish` 确认业务验收。失败会按 worker 失败/超时、停滞或轮数耗尽停止，状态为 `blocked`；修复条件后可再次运行。

## 版本识别、升级与恢复

```bash
# 已安装到目标项目的版本与受管文件状态
python3 .harness/run.py status

# 使用新版本工具升级；项目中的旧 runtime 不会自行下载新版本
python3 /path/to/new-kit/harness.py --project /path/to/project upgrade --dry-run
python3 /path/to/new-kit/harness.py --project /path/to/project upgrade

# 一次识别多个指定项目
python3 harness.py scan /path/to/project-a /path/to/project-b

# 如确实需要覆盖本地受管内容，显式选择，并记录输出 backup_id
python3 harness.py --project /path/to/project upgrade --replace-modified
python3 .harness/run.py restore BACKUP_ID
```

已初始化项目也可以用 `/harness-update` 或 `python3 .harness/run.py update --source /path/to/starlink-harness` 安全更新：
新源先 `upgrade --dry-run` 预检，再正式升级并对比 `protected_snapshot`，受保护数据变化时返回 `backup_id` / `rollback_hint`。

- `.harness/manifest.json` 记录 `kit_version`、`schema_version`、工具列表及每个受管内容的 SHA-256；一键安装额外记录 source.repository/ref/commit。
- `status` 同时展示运行 CLI 的版本和项目应用版本；缺失/修改文件会报告 drift，并返回非零退出码。
- `task.json` 记录创建时的 kit 版本，任务升级后仍保留来源版本。
- 原有规则标记以外的改动、`project.md`、`config.json`、任务和证据由项目维护，升级保留。
- 受管内容发生本地修改时默认拒绝升级；自定义角色建议放在团队自有文件中再从上下文引用。
- 安装和升级先保存 `.harness/backups/<id>.json`，恢复前检查文件是否有后续变化；恢复本身也创建可撤销备份。
- 禁止降级；未知 schema 直接拒绝。当前只支持 schema 1，不声称支持尚未定义的迁移。
- 同版本升级幂等；升级会清理未修改且已停用的旧受管文件（旧 workflow 入口、非 OpenCode 适配与 agent 文件）。详见 [版本与发布规范](docs/versioning.md)。

## 项目内结构

```text
AGENTS.md                         OpenCode 工具入口（受管标记区块）
.opencode/commands/*.md           OpenCode 斜杠命令（按需）
.harness/
  manifest.json                  项目应用版本及受管哈希
  run.py + runtime/              随项目携带的独立运行时
  CONTRACT.md                    通用工程契约
  project.md + config.json       团队维护的上下文与门禁
  roles/ + workflows/            角色与场景协议
  standards/                    纯 Markdown 规范包（只含 .md；路由在 runtime 的 standards_catalog.json）
  tasks/<id>/                    任务、上下文、交接、证据和交付
  backups/                       安装/升级变更前快照
```

建议把入口、manifest、runtime、角色、工作流和团队配置提交到业务项目 Git。任务与运行日志按团队敏感信息政策管理；备份含原文件内容，不应无审查公开发布。检查 SHA-256 是完整性/修改检测，不是供应链签名或对抗恶意 Agent 的安全边界。

## 开发资料与版本历史

- [CHANGELOG.md](CHANGELOG.md)：1.6.0 及全部历史版本的变更摘要
- [开发日志索引](development/README.md)、[开发历史 HISTORY](development/HISTORY.md)、[关键设计决策 DECISIONS](development/DECISIONS.md)、[待办 TODO](development/TODO.md)
- 发布说明 `development/releases/`、历史归档 `development/archive/`、验证记录 `development/validation/`
- [Context Pack 文件覆盖](docs/context.md)、[标准包与上下文](docs/standards.md)、[企业级规范包](standards/enterprise-harness/INDEX.md)
- [HTML 工程报告](harness-report.html)（v1.0.1 产品报告快照）

## 本仓库验证

```bash
sh -n install.sh
python3 -m unittest discover -s tests -v
python3 harness.py --help
```

当前 1.6.0 共 161 个 Python 自动化测试和 8 个 Node 测试；CI 配置了 Linux、macOS、Windows × Python 3.10/3.12/3.13 的矩阵；本地验证结果不能替代尚未运行的 CI。实现架构和边界见 [工程设计](development/design.md)，适配依据见 [官方资料](development/adapters.md)。
