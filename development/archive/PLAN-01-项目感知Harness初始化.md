# 方案 1：项目感知的 Harness 初始化（Project-Aware Init）

> 对象：ai-harness-kit / `ai-harness-kit` v0.3.1  
> 目标项目：`vue3-element-admin-master`（Vue 3 企业级中后台前端）  
> 方案性质：设计稿，先定边界、产物、数据模型和验收；暂未改代码。  
> 核心主张：`init` 之后的 Harness 应包含**从当前仓库实际探测出来的项目事实、规范、质量门禁和协作边界**，而不是一份所有项目都一样的模板。

---

## 1. 现状与问题

当前 `init --tools opencode` 只做了三件事：

1. 复制通用 runtime、`CONTRACT.md`、9 个通用角色、4 个通用工作流；
2. 生成 opencode 的 `.opencode/agents/*.md`、`.opencode/commands/harness-*.md`；
3. 写入 `AGENTS.md`，并在首次安装时创建空的 `project.md` 和 `config.json`。

因此对 `vue3-element-admin-master` 的实际结果是：

- `.harness/project.md` 只有“请填写：技术栈、目录边界、启动命令、测试命令、接口约束、交付要求。”；
- `.harness/config.json` 的 `gates` 是 `[]`；
- `.opencode/agents/harness-frontend.md` 只说“按既有组件和交互实现”，不知道项目使用 Vue 3 / Vite / TypeScript / Element Plus / Pinia；
- `quick` 工作流的建议角色还是通用的 `lead, backend, qa`；
- 没有任何 `tasks/`、验收标准、项目风险或测试现状。

这不是安装失败：ai-harness-kit 当前设计就是把“项目上下文、质量门禁”留给项目自己填。  
本方案要把这一步变成 **init 时自动分析并生成初稿**。

---

## 2. 目标 / 非目标

### 目标

1. `init` 默认对当前项目做一次只读分析，生成项目专属的：
   - 技术栈与运行环境；
   - 目录/模块职责；
   - 规范与既有约定；
   - 可运行的构建/检查/测试命令；
   - 候选质量门禁；
   - 风险、未知点和待确认事项；
   - 角色/目录所有权；
   - 术语和架构摘要。
2. 分析适用于任意仓库：Node/TypeScript、Java、Python、Go、Rust 等都能探测，不以“前端项目”为预设。
3. 生成内容带 **来源、置信度、生成时间**，不是无证据的 AI 总结。
4. 不覆盖项目已有规则；不清除人工编辑内容；可重复执行、可刷新、可报告 drift。
5. 生成结果直接接入现有 Harness 使用流：`project.md` 是入口，详细内容放 `analysis/`，gate 写入 `config.json`。

### 非目标（方案 1 范围外）

- 不做代码语义大模型摘要为必需步骤（后续可加 `--deep` 可选增强）。
- 不自动安装依赖、不自动执行构建/测试（默认只读扫描；后续 `--verify` 再执行）。
- 不代替项目已有 README、`AGENTS.md`、`CLAUDE.md`、CI 或 lint 配置。
- 不自动修改业务源码，不自动创建 git commit，不自动 push。
- 不据此宣称“测试已通过”；`init` 只生成候选 gate，真实验证仍走 `check`。

---

## 3. 设计原则

1. **Evidence first**：每条事实都记录 `source`（文件路径、字段或命令）和 `confidence`。
2. **Deterministic first**：能从 `package.json`、`pom.xml`、配置文件、CI 文件确定的，直接确定性解析；LLM 只做可选的润色，不用于编造事实。
3. **Top-level project facts, framework-neutral**：分析器先输出通用结构（project / stacks / modules / commands / quality / risks），再按语言/框架提供适配器。
4. **Unknown is a valid result**：无法确认就写 `unknown` 或 `to_confirm`，不能猜一个默认值。
5. **Generated ≠ manual**：自动生成内容可刷新；用户手写内容（`project.md` 人工区、`notes.md`）不被覆盖。
6. **Progressive disclosure**：`project.md` 只做一页导读；详细分析放 `.harness/analysis/`，Agent 按需读。
7. **Safe by default**：不读 `.env` 值、不扫二进制/依赖目录、不运行任意命令、不打印密钥。

---

## 4. 建议的安装后结构

```text
.harness/
├── CONTRACT.md                    # 原有通用契约，可把“先读 project.md / analysis”写入
├── project.md                     # 一页入口：项目摘要 + 阅读导航 + 人工补充区
├── profile.json                   # 机器可读的项目画像（稳定 schema）
├── analysis/
│   ├── overview.md                # 项目是什么、语言/框架/版本/关键文件
│   ├── architecture.md            # 模块地图、入口、数据流、依赖方向
│   ├── conventions.md             # 代码规范与真实约定（配来源）
│   ├── quality.md                 # 命令、gate 候选、测试/CI 现状、缺口
│   ├── ownership.md               # 角色 ↔ 目录/文件范围、只读边界
│   ├── risks.md                   # 风险、危险命令、未知点、待确认
│   └── glossary.md                # 项目术语 / 领域名词
├── config.json                    # gates 自动填入候选；loop 参数可保留默认
├── manifest.json                  # 仍只管理 kit 受管文件
├── ...                            # 原有 roles/ workflows/ runtime 保持不变
└── analysis/notes.md              # 可选：人工补充，永不被自动覆盖
```

### 4.1 `project.md` 的定位

`project.md` 只放 50–100 行内的短摘要，保持“先读这一页”：

- 项目名称、一句话定位；
- 技术栈与关键版本；
- 最重要的 3–8 条项目规则；
- 可运行命令的摘要；
- “继续读”链接：`analysis/architecture.md`、`analysis/quality.md` 等；
- 缺失/未知项；
- 人工补充区（可写独有约定、业务背景）。

### 4.2 `profile.json` 的定位

`profile.json` 是机器可读事实源，供：

- `init` / `analyze` 后续刷新；
- `config.json` gate 生成；
- `doctor` 检查缺项；
- 未来 prompt 模板只注入需要的片段。

不把详细 Markdown 全量塞给 Agent。

---

## 5. 分析清单（项目事实）

### 5.1 项目基础

- 项目名称、版本、License、描述；
- 仓库类型：单应用 / monorepo / 多模块 / 库 / 服务；
- 主语言、各模块语言；
- 框架与关键依赖及声明版本；
- 包管理器、锁文件、运行时与版本约束（Node/JDK/Python/Go…）；
- git 是否存在、当前分支、是否有 CI、发布版本标签；
- 已有规则入口：README、AGENTS.md、CLAUDE.md、`.editorconfig`、项目级 agent 配置。

### 5.2 命令与质量门禁

- 安装、启动/dev、build、type-check、lint、format、style、测试、E2E；
- 每条候选 gate 的 argv、工作目录、建议 timeout；
- gate 是否可能修改源码、lockfile、生成物；
- 明确区分“可运行检查”和“会改文件的格式化命令”；
- 当前测试框架/测试目录/测试命令；
- CI 已执行的检查，与本地命令的差异；
- 缺口：无 test、无 lint、无 build、命令未经实际验证等。

### 5.3 代码规范与既有约定

- formatter/linter/stylelint/tsconfig 真实生效规则摘要；
- 目录职责与文件命名；
- 组件/模块写法（如 `<script setup lang="ts">`、props/emits 约定）；
- API 层、错误处理、鉴权、路由、权限、i18n、主题、布局等；
- 生成代码/自动生成文件的边界；
- 来自 README、AGENTS.md、CLAUDE.md、其它工具规则中的硬性约束；
- 规范冲突时：记录冲突并标出优先来源，不静默合并。

### 5.4 架构与领域

- 入口点、路由、页面/模块结构；
- 模块依赖方向、共享代码、公共组件；
- 数据流与接口层（如 `src/api` → `src/stores` → `views`）；
- 数据模型/数据库迁移/接口契约；
- 外部服务、Mock 环境、运行时环境变量**名称**与用途；
- 术语表（glossary）。

### 5.5 Harness 协作配置

- 角色 ↔ 目录/文件的所有权映射；
- 只读范围、危险操作、必须人工确认的动作；
- 适合的默认 workflow：`quick / complex / bugfix / research`；
- 默认任务模板字段：目标、非目标、范围、验收标准、验证命令；
- 并行任务约束：worktree、文件所有权；
- 禁止事项（不提交密钥、不自动部署、不随意改 lockfile…）。

### 5.6 风险与未知

- 未配置质量门禁；
- 无测试 / 无 CI / 无 type-check；
- 文档与真实脚本不一致；
- 依赖缺失、运行环境版本不满足；
- 无法从仓库确认的假设 — 标为 `unknown`；
- 高风险操作（deploy、迁移、发布、写入生产配置）。

---

## 6. 证据与置信度模型

所有自动事实都用统一记录，例如：

```json
{
  "value": "pnpm build",
  "source": "package.json#scripts.build",
  "confidence": "verified",
  "method": "manifest",
  "generated_at": "2026-12-18T12:00:00Z"
}
```

置信度约定：

| 值 | 含义 |
|---|---|
| `verified` | 来自 manifest/有效配置文件；或本轮实际运行验证通过（本方案默认不运行） |
| `inferred` | 从目录结构/命名/代码模式推断，明确不是保证 |
| `unknown` | 无法确认，留给人工或后续任务 |
| `conflict` | 多个来源矛盾，保留双方来源 |

规则优先级（高到低）：

1. 实际配置文件（`package.json` scripts、`pom.xml`、CI 等）；
2. 项目已有规则（AGENTS/CLAUDE/README/`.editorconfig`）；
3. 代码结构与命名模式（`inferred`）；
4. Harness 通用模板（最低，不能覆盖项目规则）。

不允许把 `inferred` 当成 `verified` 写入门禁。

---

## 7. `profile.json` 最小 schema 草案

```json
{
  "schema_version": 1,
  "generated": {
    "by": "ai-harness",
    "kit_version": "0.3.1",
    "at": "2026-12-18T12:00:00Z",
    "input_digest": "sha256:...",
    "scope": ["package.json", "pnpm-lock.yaml", "tsconfig.json"]
  },
  "project": {
    "name": "vue3-element-admin",
    "version": "4.15.1",
    "license": "MIT",
    "kind": ["web-application"],
    "description": "Vue3 + Vite + TypeScript 企业级中后台前端"
  },
  "stacks": [
    {"id": "vue", "declared": "^3.5.41", "source": "package.json#dependencies.vue"},
    {"id": "vite", "declared": "~8.2.4", "source": "package.json#devDependencies.vite"}
  ],
  "runtime": {
    "node": "^24.0.0",
    "package_manager": {"name": "pnpm", "version": "10.34.5"},
    "source": "package.json#engines / packageManager"
  },
  "modules": [
    {"path": "src/api", "role": "api"},
    {"path": "src/stores", "role": "state"},
    {"path": "src/views", "role": "pages"}
  ],
  "commands": {
    "install": ["pnpm", "install"],
    "dev": ["pnpm", "dev"],
    "build": ["pnpm", "build"],
    "typecheck": ["pnpm", "type-check"],
    "lint_check": ["pnpm", "lint:check"],
    "format_check": ["pnpm", "format:check"],
    "style_check": ["pnpm", "style:check"],
    "test": []
  },
  "gates": [
    {
      "name": "typecheck",
      "argv": ["pnpm", "type-check"],
      "timeout_seconds": 180,
      "status": "candidate",
      "confidence": "verified",
      "source": "package.json#scripts.type-check"
    }
  ],
  "gaps": [
    {"id": "no-test", "severity": "warning", "detail": "未发现 test 脚本或测试框架配置"}
  ],
  "risks": [
    {"id": "mutating-lint", "detail": "pnpm lint 内含 --fix，不应直接作为 gate"}
  ],
  "unknowns": [
    {"id": "test-strategy", "question": "是否需要补 Vitest/Playwright？"}
  ]
}
```

> 示例表示意结构，实际字段以实现时定义的 `schema_version` 为准。

---

## 8. 分析器结构（用来自动探测）

新增模块（均在 `harnesskit/` 下，保持纯标准库）：

```text
harnesskit/
├── analyze.py                # 分析编排：扫描、合并、渲染、差异
├── profile.py                # schema、归一化、序列化、evidence 校验
├── analyzers/
│   ├── __init__.py           # detector registry
│   ├── base.py               # DetectionResult / Evidence 通用类型、忽略规则
│   ├── javascript.py         # package.json、pnpm-workspace、tsconfig、Vite/Next、lint、CI…
│   ├── python.py             # pyproject.toml、requirements、pytest、ruff/mypy、tox…
│   ├── java.py               # pom.xml / build.gradle、wrapper、JUnit、application*.yml…
│   ├── go.py                 # go.mod / go.work / Makefile / golangci-lint…
│   ├── rust.py               # Cargo.toml / Cargo.lock / clippy…
│   └── generic.py            # 通用：目录、README、AGENTS/CLAUDE、编辑器配置
└── render.py                 # 渲染 project.md 与 analysis/*.md
```

设计要点：

- 每个 detector 只负责识别“本生态的 manifest/工具配置/命令/规则”，返回归一化事实；
- `analyze.py` 负责合并：多个 detector 可以补充同一字段，冲突时保留冲突记录；
- 不支持的生态不报错：仍有 generic 结果，并把 unknown 写出来；
- 所有扫描固定忽略 `.git`、`node_modules`、`dist`、`build`、`.next`、`coverage`、`.venv` 等；
- 不 follow symlink，不读二进制，不读敏感值；只记录 `.env` 的变量名；
- 文件读取设上限（例如只读 README 前 100KB），避免大仓库卡死；
- 结果排序稳定，保证重复执行 diff 可比较。

### 8.1 Gate 自动生成规则

从脚本名/构建文件的明确命令映射：

- 优先 `type-check`、`typecheck`、`check`、`lint:check`、`format:check`、`style:check`、`test`、`build`；
- 拒绝自动选入：名称含 `fix`、`write`、`deploy`、`publish`、`migrate`、`release`、`seed`，或命令参数含 `--fix`/`--write` 的脚本；
- 对选入的 gate，还要检查脚本内容是否含这些修改性参数；
- 只是 `candidate`，不自动执行；`doctor` 需显示“未经验证”；
- `gates` 为空不能算完整初始化，应给出 gap；
- 当前 Vue 项目中的典型结果：`pnpm type-check` 可；**`pnpm lint` 不可直接用**（脚本含 `--fix`），应使用 `pnpm lint:check`；没有 test 脚本 → `gaps` 中明确列“无测试”，不要伪造 test gate。

### 8.2 不应做的事

- 不把 `package.json` 里所有 scripts 盲目转换为 gate；
- 不把 README 中“看起来像命令”的句子直接执行或当成已验证；
- 不自动跑 `pnpm install`、`pnpm build` 等会改文件/安装依赖的命令；
- 缺少依赖时，不把“命令不存在”写成项目事实，应写 `env_not_ready` / `unverified`。

---

## 9. Init / Analyze 流程与 CLI

### 9.1 命令

在现有 CLI 基础上增加：

```text
python3 .harness/run.py analyze            # 只分析当前项目，刷新 .harness/analysis + profile
python3 .harness/run.py analyze --dry-run  # 打印将写/改的内容，不写入
python3 .harness/run.py analyze --refresh  # 重新扫描并更新自动生成区
```

`init` 默认在复制通用文件后自动执行分析（除非 `--no-analyze`）：

```text
python3 harness.py --project <dir> init --tools opencode [--no-analyze] [--dry-run]
```

`upgrade` 规则：

- 升级 kit 受管文件时，保留人工编辑的 `project.md`/`config.json`/`analysis/`；
- 可提示 `analyze` 刷新；不强制覆盖；
- `dry-run` 也要显示“将要生成的项目分析文件清单”。

### 9.2 执行顺序

```text
1. detect      识别仓库根、manifest、语言、包管理器、已有规则文件
2. scan        读取配置、README、CI、目录结构（限制范围，忽略生成物）
3. normalize   detector 结果汇总为 profile.json 事实（带 evidence/confidence）
4. derive     生成 commands / gates candidates / gaps / risks / ownership
5. render     生成 project.md、analysis/*.md、profile.json
6. write      只写缺失或可安全刷新的生成区；保留人工区
7. report     打印生成了什么、哪些是 unknown、哪些 gate 只是 candidate
```

### 9.3 幂等与更新

- `profile.json` 含 `input_digest`（manifest/config/README 等输入指纹）；没有变化时不改文件。
- 自动生成区用明确 marker 标识，例如：
  ```text
  <!-- ai-harness:analysis:begin -->
  <!-- ai-harness:analysis:end -->
  ```
  只替换 marker 内内容；marker 外的人工补充永不覆盖。
- 若 `project.md` 已被用户改过：不覆盖，单独在 `analysis/` 中更新并在输出里提示“人工区未更新”。
- 人工补充可放 `analysis/notes.md`（不在自动覆盖范围）。
- `manifest.json` 仍只管理 kit 受管文件；`project.md`、`config.json`、`analysis/` 属项目数据，不加入受管哈希，不然每次刷新都变成 drift。

### 9.4 Doctor

新增提示：

- `分析文件不存在` / “缺少项目上下文”；
- 有候选 gate 但 `status != verified`（未实际跑过）；
- “无测试 / 无 gate / 无 CI”；
- 摘要的输入已变化（`input_digest` 不一致）→ 建议 `analyze --refresh`。

---

## 10. 安全与隐私边界

- 不读取 `.env*` 的值；可读取**变量名**用于“环境变量说明”。
- 不把密钥、token、cookie、私钥写入生成文件或日志。
- 不跟随 symlink，不扫描 `.git` 内部对象，不扫描大二进制和依赖目录。
- 不执行外部网络请求；`init` 默认不执行项目命令。
- 不解析 `npm` 脚本中的任意命令并自动运行；只把 argv 写入 `config.json`，由用户用 `check` 显式执行。
- 生成的 “规范” 必须以已有文件为依据；无法确认是规则 vs 猜测时标 `inferred`，不写成命令。
- 保留现有 `AGENTS.md`/`CLAUDE.md` marker 合并机制，不覆盖用户原文。

---

## 11. 以 `vue3-element-admin-master` 为例的预期结果

### 应该探测到的事实

- 项目：`vue3-element-admin`，版本 `4.15.1`，MIT；
- 技术栈：Vue 3.5、Vite 8、TypeScript 6、Element Plus、Pinia、Vue Router、Axios、UnoCSS；
- 运行时：Node `^24.0.0`；`packageManager: pnpm@10.34.5`；
- 主要目录：`src/api`（接口）、`src/components`、`src/composables`、`src/layouts`、`src/router`、`src/stores`、`src/views`、`src/utils`、`types`、`mock`；
- 约定：`<script setup lang="ts">` 组件；使用项目现有 ESLint/Prettier/Stylelint；脚本使用 pnpm。

### 应该生成的 gate 候选

```json
[
  {"name": "typecheck", "argv": ["pnpm", "type-check"], "timeout_seconds": 180},
  {"name": "lint", "argv": ["pnpm", "lint:check"], "timeout_seconds": 180},
  {"name": "format", "argv": ["pnpm", "format:check"], "timeout_seconds": 180},
  {"name": "style", "argv": ["pnpm", "style:check"], "timeout_seconds": 180},
  {"name": "build", "argv": ["pnpm", "build"], "timeout_seconds": 300}
]
```

同时必须记录：

- **不把 `pnpm lint` 当 gate**：该脚本包含 `--fix`，会修改源码；
- **没有 test 脚本 / Vitest / Playwright 配置 / 测试文件** → `quality.md` 和 `profile.json.gaps` 中明确写“缺少自动化测试”，不能生成假的 test gate；
- 当前没有 git 目录 → `project.git = null`，在 `risks.md` 提示“无法使用 git 差异/提交追踪”；
- 运行 gate 前需要先 `pnpm install` → `quality.md` 的“环境准备”。

---

## 12. 实施拆分（后续代码改动）

| 阶段 | 内容 | 主要文件 |
|---|---|---|
| 1 | schema/evidence 类型与校验；通用扫描工具 | `harnesskit/profile.py`、`harnesskit/analyzers/base.py` |
| 2 | JS/TS、Python、Java、Go、Rust detectors；generic fallback | `harnesskit/analyzers/*.py` |
| 3 | `profile.json` + `analysis/*.md` + `project.md` 渲染/合并 | `harnesskit/analyze.py`、`harnesskit/render.py` |
| 4 | CLI：`analyze` 子命令；`init` 默认调用；`--no-analyze`；`doctor` 提示 | `harnesskit/cli.py`、`harnesskit/install.py` |
| 5 | 受管/人工分区、marker、input_digest、refresh/drift | `install.py`、storage/manifest 逻辑 |
| 6 | 测试：fixture 仓库、幂等、刷新、冲突、敏感文件、无栈 fallback | `tests/` |
| 7 | README/CONTRACT/版本说明更新，vue demo 验收 | `README.md`、版本文件 |

### 验收标准

- 在全新 `vue3-element-admin-master` 上 `init --tools opencode` 后：
  - `project.md` 不再是“请填写”模板，包含真实栈/命令/目录摘要；
  - `profile.json` 存在且 schema 校验通过；
  - `analysis/*.md` 至少生成 overview / architecture / conventions / quality / ownership / risks；
  - `config.json.gates` 包含上述 5 个候选 gate，且未包含 `pnpm lint`；
  - `doctor` 不再只有“尚未配置质量门禁”，而能报告“候选 gate 尚未实测 / 缺少测试 / 无 git”；
  - 再次 `analyze` 幂等；人工改 `project.md` 后不会被覆盖。
- 新建一个无 manifest 的普通目录：`init` 成功，生成最小 generic 分析，不编造命令。
- 安装升级不回退人工内容；`status` 不能因为自动分析文件而永久报 drift。
- 现有 38 个测试全部通过，新增 detector tests 使用临时 fixture、不访问网络。

---

## 13. 待确认（如无异议按推荐项执行）

1. **`init` 是否默认自动分析？** 推荐：是；**不安装依赖、不执行命令**，只读扫描 + 生成；用 `--no-analyze` 可关。
2. **是否允许自动填 gate？** 推荐：填写“候选 gate”，只选相对安全的检查；状态标 `candidate`，`doctor` 显示未验证。
3. **首版是否引入 LLM 生成？** 推荐：不；先用确定性探测。后续可加 `analyze --deep` 做可选润色，但必须保留 evidence。
4. **生成文件粒度**：推荐 `profile.json` + `analysis/` 6 个主题 + 短 `project.md` 索引；不把所有内容堆进 `project.md`。
5. **是否保存成 kit 的受管文件？** 不。`analysis/`、`profile.json`、`project.md` 属于**项目数据**，独立于 `manifest.json` 的受管文件哈希；升级只保留/保护，不充当模块升级源。

---

## 14. 和现有 `ai-harness-kit` 的兼容性

- 保持现有命令入口：`init` / `upgrade` / `status` / `doctor` / `task` / `check` / `loop` 不变；
- 现有 9 角色与 4 工作流保持通用，不写死 Vue；通过 `project.md` / `analysis/` / `ownership` 向角色提供项目语境；
- `CONTRACT.md` 可加一条：优先读 `.harness/project.md`，再按需读 `analysis/`；项目事实以 `profile.json` 的 evidence/confidence 为准；
- 新分析模块仍然**只使用 Python 标准库**，不引入第三方依赖；
- 与 v0.3.1 的现有 manifest、backup、drift、restore 机制兼容；
- 版本建议：本次是新的 minor 功能（如 `0.4.0`），并保持旧项目可 upgrade、可回退。
