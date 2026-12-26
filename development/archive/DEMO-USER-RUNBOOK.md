# 模拟用户：从干净 demo 初始化 Harness 并完成一个需求

## 0. 当前状态

已清理 `vue3-element-admin-master/` 中的 harness 内容：

- 删除：`.harness/`、`.opencode/`、`AGENTS.md`
- 未改：业务源码、`package.json`、`pnpm-lock.yaml` 等
- 清理前完整备份（含升级后的 v0.4 harness）：`/Users/haofuyang/Desktop/Harness/demo-harness-v04-backup.tar.gz`
- 确认：`opencode mcp list` 输出 `No MCP servers configured`

## 1. 初始化（用户第一步）

可以直接运行准备的单步脚本（内部只调用已安装的 harness 源码，不安装依赖）：

```bash
bash /Users/haofuyang/Desktop/Harness/demo-user-init.sh
```

或手工跑：

```bash
cd /Users/haofuyang/Desktop/Harness/vue3-element-admin-master
python3 ../starlink-harness/harness.py --project . init --tools opencode
python3 .harness/run.py status
python3 .harness/run.py doctor
```

预期：

- `status`: `project_version` 和 `kit_version` 都是 `0.7.0`，`tools: ["opencode"]`，`drift: []`
- 生成 `.harness/profile.json`、`.harness/analysis/*.md`、`.harness/roles/index.json` 等
- `doctor` 自动给出 gates：`typecheck, lint, format, style, build`
- `.harness/config.json` 的 gates 已自动填好（无需手工改）
- `doctor` 会有 warning：当前项目没有 test 脚本（这是真实的 gap）
- v0.7 起不安装内置 skill / MCP：`.opencode/` 应只有 `commands/` 与 `agents/` 任务入口；
  `opencode mcp list` 应显示 `No MCP servers configured`

## 2. 安装项目依赖（在开始实现前跑一次）

```bash
cd /Users/haofuyang/Desktop/Harness/vue3-element-admin-master
pnpm install
```

说明：

- 项目 `packageManager` 是 `pnpm@10.34.5`；在这个目录下直接运行 `pnpm` 会自动选对版本。
- 当前 shell 的 Node 是 v22.23.1，而项目 `engines.node` 声明 `^24.0.0`。
  如果 `pnpm install` 或后续 `build` 因 Node 版本失败，可以先 `nvm install 24 && nvm use 24`，再回到本目录重试。
- 不要改 `package.json`、`pnpm-lock.yaml` 或删 gate 来绕开失败。

## 3. 打开 OpenCode 会话，输入需求（用户第二步）

```bash
cd /Users/haofuyang/Desktop/Harness/vue3-element-admin-master
opencode
```

进入 OpenCode 之后，输入下面这一行（也保存在 `demo-user-task.md`）：

```text
/harness-bugfix 修复登录页密码输入被 trim 的问题：src/views/login/index.vue 中密码输入框使用了 v-model.trim，导致用户密码的首尾空格被意外删除。只移除密码字段上的 trim，保留用户名和验证码的 trim；不改变登录接口、类型、其他表单行为，不增删依赖，不改 lockfile。验收：密码输入框绑定为 v-model="loginFormData.password"；用户名和验证码仍保留 .trim；pnpm run type-check、pnpm run lint:check、pnpm run format:check、pnpm run style:check、pnpm run build 全部通过。项目当前没有测试框架，不要谎称新增或通过自动化测试；在交付说明中写明未覆盖项。按 Harness 流程创建任务、定位根因、修复、验证并交付。
```

这个命令会触发 `.opencode/commands/harness-bugfix.md`，由主 Agent 按 Harness workflow 建任务、定位、修复、验证。

如果需要 agent 问你问题：让它按 `demo-user-task.md` 的验收标准执行即可。

## 4. 作为“用户”复核并确认交付

等 OpenCode 会话结束后，在终端检查：

```bash
cd /Users/haofuyang/Desktop/Harness/vue3-element-admin-master

# 找到 task id（例如 login-password-trim）
python3 .harness/run.py task list

# 查看分析 / 门禁状态
python3 .harness/run.py doctor

# 复核密码字段没有 trim，用户名/验证码仍有 trim
grep -n 'v-model.*loginFormData\.' src/views/login/index.vue

# 若 agent 还没跑，或你想亲自确认：用真实 task id 替换 login-password-trim
python3 .harness/run.py check login-password-trim
python3 .harness/run.py task show login-password-trim

# 人工确认业务验收后，才执行 finish（把 task id 和 summary 换成你的）
python3 .harness/run.py task finish login-password-trim --summary "已确认密码不再 trim，其它输入保持原行为；五个 pnpm gate 全部通过；项目无自动化测试。"
```

接着可以刷新因为源码变化而过期的项目分析：

```bash
python3 .harness/run.py analyze --refresh
python3 .harness/run.py doctor
```

此时 `doctor` 的 `analysis.stale` 应为 false。可以查看：

- `.harness/tasks/<task-id>/task.json` — 任务状态/验收/最后检查
- `.harness/tasks/<task-id>/delivery.md` — 交付说明
- `.harness/tasks/<task-id>/runs/<run-id>/check.json` — 真实 gate 证据
- `.harness/logs/events.jsonl` — 跨任务事件
- `.harness/profile.json`、`.harness/analysis/quality.md` — 项目分析

## 5. 回到干净状态（可选）

```bash
cd /Users/haofuyang/Desktop/Harness/vue3-element-admin-master
rm -rf .harness .opencode AGENTS.md
```

（若已装依赖，`node_modules` 可自行决定是否保留；它不参与源码指纹。）

如果需要恢复清理前的 v0.4 安装（不是重新初始化），可以用：

```bash
cd /Users/haofuyang/Desktop/Harness/vue3-element-admin-master
tar -xzf ../demo-harness-v04-backup.tar.gz
```
