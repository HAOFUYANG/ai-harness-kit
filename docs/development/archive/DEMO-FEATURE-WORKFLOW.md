# 在已初始化的 vue3-element-admin demo 里开发一个功能

当前状态：`vue3-element-admin-master` 已跑过 v0.4 初始化，`tools=["opencode"]`，`gates` 为
`typecheck / lint / format / style / build`，还没有任务，项目还没有 `node_modules`，也没有 `.git`。

## 0. 开始前的准备

```bash
cd /Users/haofuyang/Desktop/Harness/vue3-element-admin-master

# 安装项目依赖（gate 要有 node_modules 才能跑）
pnpm install

# 如果因为 Node 版本失败（项目声明 ^24，本机当前是 22.23.1）：
# nvm install 24 && nvm use 24 && pnpm install

# 建议：建立基线提交，之后方便看 diff 和回滚（当前没有 .git）
git init
git add .
git commit -m "chore: baseline before harness task"

# 可选：先自己确认基线命令能跑
pnpm run type-check
pnpm run lint:check
```

> 不要用 `pnpm lint` 当门禁：它带 `--fix`，会修改源码。`doctor` 已经选了安全的 `pnpm run lint:check`。

## 1. 选 workflow

| 场景 | 命令 |
|---|---|
| 小功能、单模块、可快速验收 | `/harness-quick 需求描述` |
| 跨模块、需要设计/拆解、较大功能 | `/harness-complex 需求描述` |
| Bug 修复 | `/harness-bugfix 现象和复现` |
| 技术/产品调研 | `/harness-research 调研问题` |

这些小命令是输入给 **OpenCode 会话**的，不是系统 shell。

```bash
opencode
```

在会话里输入（示例需求）：

```text
/harness-quick 为登录页增加浏览器密码管理器自动填充支持：给用户名输入框加 autocomplete="username"，密码输入框加 autocomplete="current-password"。只改 src/views/login/index.vue，不改登录逻辑，不新增依赖。验收：两个属性存在；pnpm run type-check、pnpm run lint:check、pnpm run format:check、pnpm run style:check、pnpm run build 全部通过；项目目前没有自动化测试，请如实记录未覆盖项。
```

如果是较大的功能，用 `/harness-complex ...`，把需求写得更完整：

```text
/harness-complex 给用户管理页面增加【功能】。
用户场景：……
范围：……
验收：
1. ……
2. `pnpm run type-check`、`pnpm run lint:check`、`pnpm run format:check`、`pnpm run style:check`、`pnpm run build` 通过；
3. 不修改【边界】，不新增依赖。
```

好需求要写清：**目标 / 用户场景 / 范围或非目标 / 可观察的验收 / 需要跑的验证命令**。
如果没写验收，Harness 的 Manager 会先问，或者建出空验收的任务（`finish` 会拒绝）。

## 2. 命令进去后，Agent 会做什么

`/harness-quick ...` 会引导 OpenCode 主 Agent：

1. 读 `.harness/CONTRACT.md`、`.harness/project.md`、`.harness/profile.json`、相关 `analysis/`；
2. 调 `python3 .harness/run.py task new quick "<标题>" --accept "<验收>"` 创建任务；
3. 读 `.harness/tasks/<task-id>/{brief.md,task.json,plan.md,context.md}`；
4. 按 workflow 和角色任务实现；需要时用 `task delegate` 写 `handoff.md` 并收集 `result.md`；
5. 修改代码，持续更新 `context.md`；
6. 运行 `python3 .harness/run.py check <task-id>`，把真实 gate 结果写入 `tasks/<id>/runs/<run-id>/`；
7. 失败要修因再 check；最后由**你**确认业务验收，才执行 `task finish`。

Agent 有充分上下文时直接做；有歧义会通过 Human gate 问你。不要只看它说“完成”，要看 check 证据。

## 3. 运行中你可以自己查

```bash
cd /Users/haofuyang/Desktop/Harness/vue3-element-admin-master
python3 .harness/run.py task list
python3 .harness/run.py task show <task-id>
python3 .harness/run.py doctor
python3 .harness/run.py task next
```

任务文件：

```text
.harness/tasks/<task-id>/
├── task.json          # 状态、验收、subtasks、last_check
├── brief.md           # 目标 + 验收
├── plan.md            # 执行计划
├── context.md         # 发现/决策/证据/阻塞/下一步
├── delivery.md        # finish 后产生
├── subtasks/<id>/     # 有 delegate 时才有 handoff/result/review
└── runs/<run-id>/     # 真实 gate/worker 证据
```

## 4. 完成后：用户验收 + finish

```bash
# 看最后检查是否 passed
python3 .harness/run.py task show <task-id>

# 需要时自己重跑（建议）
python3 .harness/run.py check <task-id>

# 人工检查代码/行为；确认验收后
python3 .harness/run.py task finish <task-id> --summary "已实现并通过验收；五项 gate 通过，项目暂无自动化测试。"

# 源码变化后刷新项目事实分析
python3 .harness/run.py analyze --refresh
python3 .harness/run.py doctor
```

`checks_passed` 只是机械检查通过，不等于业务完成。
当前 demo 没有测试框架，因此 `doctor` 会一直提示“无 test 脚本”。若你的功能需要自动化测试，
请在需求中明确说明要新增测试及其依赖；否则至少要在人工验收时做真实浏览器/交互检查。

## 5. 最短路径速记

```bash
cd /Users/haofuyang/Desktop/Harness/vue3-element-admin-master
pnpm install
opencode
# 会话里：
/harness-quick 你的功能描述 + 验收标准
# 等 Agent 完成 → 人工确认 → 
python3 .harness/run.py task list
python3 .harness/run.py task finish <task-id> --summary "已人工确认"
```
