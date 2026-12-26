# 安装、升级与 npm 分发

## npm 全局安装（OpenCode `/starlink-init`）

前提：**Node.js 18+**、**Python 3.10+**。npm 包名为 `starlink-harness`。

```bash
npm install -g starlink-harness

cd /path/to/business-project
opencode
```

在 OpenCode 中输入：

```text
/starlink-init
```

安装脚本会把 `/starlink-init` 写到 OpenCode 的全局命令目录：

```text
~/.config/opencode/commands/starlink-init.md
```

如果设置了 `OPENCODE_CONFIG_DIR` / `XDG_CONFIG_HOME`，安装脚本会按该配置定位；
也可以用 `STARLINK_OPENCODE_COMMANDS_DIR` 显式指定命令目录。已有且不是本包管理的
`starlink-init.md` 不会被覆盖。

`/starlink-init` 实际执行：

```bash
starlink-harness init --tools opencode
```

它会将 `.harness/` 以及 OpenCode 的任务命令安装到当前项目。项目已经初始化时会提示改用下面
的升级流程。

### 更新到已有项目 `.harness`

npm 升级只替换全局 CLI 和 `/starlink-init` 命令，不会自动修改已有业务项目。确认新版本后，
在项目目录运行：

```bash
npm install -g starlink-harness@latest
cd /path/to/business-project
starlink-harness upgrade --tools opencode --dry-run
starlink-harness upgrade --tools opencode
starlink-harness status
```

`--dry-run` 只输出将修改/清理的文件与冲突列表，不写项目。正式升级会先写
`.harness/backups/<backup_id>.json`，并返回 `protected_unchanged`、`changed`、`removed`
和 `backup_id`：

- 保留：`.harness/tasks/`、`.harness/logs/events.jsonl`、`.harness/project.md` 的人工补充区、
  `.harness/config.json` 的用户配置、`.harness/custom/` 自定义角色/工作流/标准包与项目自有文件；
- 更新：受管 role / workflow / 命令 / 契约 / 标准包 / runtime 与 `.opencode/commands/`；
- 清理：未修改且新版不再生成的旧受管文件（例如旧 workflow 命令、非 OpenCode 适配、旧模板）；
  用户修改过的旧文件会保留并停止受管，不会静默删除；
- 冲突：修改过的受管文件或同名文件默认阻止升级，必须人工合并或显式
  `--replace-modified`（仍先备份）；
- 回滚：`python3 .harness/run.py restore <backup_id>`。

项目内的 `/harness-update` 在没有 `.harness/update.json` 源时也会优先使用本机全局
`starlink-harness upgrade --tools opencode`；如果使用 Git checkout 更新，仍可传
`--source /path/to/starlink-harness`。两种路径都会检查保护快照并返回 `protected_unchanged`。
`update --source` 默认不把本机绝对路径写入 `.harness/update.json`，避免机器相关路径随业务仓库提交；
如需以后复用本地 checkout 源，可显式附加 `--save-source`。

如果 npm 使用了 `--ignore-scripts`、npm 12+ 默认拦截 `postinstall`（出现
`install-scripts ... blocked` 警告），或全局命令未写入，可手动补装：

```bash
starlink-harness install-opencode-command
# 需要 TUI 状态侧边栏时
starlink-harness install-opencode-tui
```

npm 12+ 也可以在重装时显式允许脚本：`npm install -g starlink-harness --allow-scripts=starlink-harness`。

如果 `npm install -g starlink-harness@latest` 后 `starlink-harness --version` 仍是旧版本，
通常是 npm 缓存了旧 packument；运行 `npm install -g starlink-harness@latest --prefer-online`
或清理 npm 缓存后重新安装并复核版本。

Node 只负责启动器；Harness 运行时仍是 npm 包内置的 Python 标准库代码。可用
`STARLINK_PYTHON` 或 `HARNESS_PYTHON` 指定 Python 解释器。初始化后重新加载/重启 OpenCode；
OpenCode 懒加载命令，首次如果不显示 `/starlink-init`，稍等或重开一次。

## 自带 OpenCode 状态侧边栏

同一 npm 包的 `./tui` 导出是一个可选的 OpenCode V2 TUI 插件。全局安装时
`postinstall` 会把本包的绝对安装目录加到 `~/.config/opencode/cli.json` 的 `plugins`
（而不是要求先从 npm registry 解析包名，所以本地 tarball 也可用）；
重新加载 OpenCode 后，在有 `.harness/` 的项目侧边栏会出现 `HARNESS` 区块：

- 当前未完成任务的 workflow、状态、roles
- check 是否通过 / 已过期
- 待补 evidence、当前 workflow 与 roles
- 当前 OpenCode session 的 context tokens 和费用（如果宿主提供）

纯键盘入口是 `/harness-status`；它显示与侧边栏相同的任务摘要。
插件只读 `.harness/tasks` / `workflow` / `profile` 和宿主已有 session API；
不读 sqlite、`auth.json`，不发网络请求，不运行 git / shell。Windows 路径统一用
`node:path` 处理，不依赖鼠标操作。

如果侧边栏没有出现，可用诊断文件确认插件是否加载：

```bash
STARLINK_TUI_DEBUG_FILE=/tmp/starlink-tui.log opencode
```

文件出现 `setup` 行表示 TUI 插件已加载；`refresh directory=... available=...` 会显示它
正在读取哪个目录。没有 `setup` 行时，通常是 `cli.json` 未生效或当前 OpenCode 版本不支持 TUI 插件。

如果 npm 使用 `--ignore-scripts`：

```bash
starlink-harness install-opencode-tui
```

不需要侧边栏时：

```bash
starlink-harness uninstall-opencode-tui
# 或在安装时跳过
STARLINK_NO_TUI=1 npm install -g starlink-harness
```

卸载前先清理本包写入的 OpenCode 命令和 TUI 插件项（当前 npm 10 的全局
`npm uninstall` 不会执行包内的卸载生命周期脚本，所以这一步不能省）：

```bash
starlink-harness uninstall-opencode
npm uninstall -g starlink-harness
```

`uninstall-opencode` 会删除带 `starlink-harness:managed` 标记的全局 `starlink-init.md`，
并从 OpenCode `cli.json` 的 plugins 中移除本包的安装路径；不会动其他插件。
也可以分开执行 `uninstall-opencode-command` 和 `uninstall-opencode-tui`。

> 说明：当前 Harness 仅支持 OpenCode 适配；TUI 是 OpenCode V2 适配层。
> Windows 上可按需通过 `STARLINK_NO_TUI=1` 或上述停用命令回退到纯 CLI。

## Git 仓库与一键安装

## 用户安装

前提：Python 3.10+、Git；使用 macOS、Linux 或 WSL 的 POSIX shell。curl 用于取得脚本，安装器用 Git 下载指定源。原生 Windows 可继续使用 Python 入口；PowerShell 安装器暂未实现。

仓库：[HAOFUYANG/starlink-harness](https://github.com/HAOFUYANG/starlink-harness)（当前为私有仓库，需要 GitHub 访问权限）。安装到当前业务项目：

```bash
cd /path/to/business-project
curl -fsSL https://raw.githubusercontent.com/HAOFUYANG/starlink-harness/v1.7.0/install.sh | sh
```

这条命令默认安装当前脚本对应的固定版本 v1.7.0。目标项目未初始化时执行 init，已初始化时执行 upgrade；不需要保留源码 checkout，不需要 sudo、pip 或修改 PATH。

install.sh 已预设 `DEFAULT_REPO=HAOFUYANG/starlink-harness`，无需用户重复提供仓库地址。需要选择工具或目标项目时可附加参数：

```bash
curl -fsSL https://raw.githubusercontent.com/HAOFUYANG/starlink-harness/v1.7.0/install.sh \
  | sh -s -- --project /path/to/project --tools opencode
```

也可以先下载审阅，再运行：

```bash
curl -fsSL https://raw.githubusercontent.com/HAOFUYANG/starlink-harness/v1.7.0/install.sh -o /tmp/ai-harness-install.sh
sh /tmp/ai-harness-install.sh --repo HAOFUYANG/starlink-harness --project /path/to/project --dry-run
sh /tmp/ai-harness-install.sh --repo HAOFUYANG/starlink-harness --project /path/to/project --tools opencode
```

## 参数与版本

| 参数 | 行为 |
| --- | --- |
| `--repo OWNER/REPO` | GitHub 简写，也支持 HTTPS/SSH Git URL 或本地 Git 路径 |
| `--project DIR` | 安装到指定项目；默认调用脚本时所在目录 |
| `--version 0.3.0` | 获取 v0.3.0 tag，并验证代码报告的版本相符；允许 v 前缀 |
| `--ref main` | 显式选择分支、tag 或完整 commit；与 --version 互斥 |
| `--tools opencode` | 选择适配器；当前仅支持 `opencode`，省略时默认安装 OpenCode |
| `--mode auto/init/upgrade` | 默认自动判断，也可强制模式 |
| `--dry-run` | 获取源码并预览，不写目标项目 |
| `--replace-modified` | 显式覆盖有冲突的受管内容，保留备份；默认拒绝覆盖 |
| `--python /path/to/python3` | 指定 Python，也可设 HARNESS_PYTHON |

`HARNESS_REPO` 可作为 --repo 的默认值。预设的 DEFAULT_REPO 只用于省略参数；运行时参数优先。安装器需要 0.3.0+ 源码，旧版本仍可从其 checkout 使用 Python 入口安装。

例如安装到含空格的路径：

```bash
sh install.sh --repo HAOFUYANG/starlink-harness --version v0.3.0 \
  --project '/path/to/my project' --tools opencode
```

对于其他 Git 服务，提供完整 URL；脚本可以从对应服务的 raw 文件链接下载，不依赖 GitHub API 或 Release API。

## 升级与追溯

安装新版本时重新运行对应版本的脚本；auto 模式自动升级。默认保留冲突保护，不自动覆盖团队定制文件。

维护者发布 v0.4.0 后，用户可执行（此版本仅为说明格式，当前尚未发布）：

```bash
curl -fsSL https://raw.githubusercontent.com/HAOFUYANG/starlink-harness/v0.4.0/install.sh \
  | sh -s -- --repo HAOFUYANG/starlink-harness --version 0.4.0
```

开发测试也可以显式 `--ref main` 或使用完整 commit。分支和 tag 可能被移动；manifest 的 source.commit 记录本次实际检出的完整 commit，不把分支名当作唯一版本证据。需要不可变复现时使用完整 commit。

```bash
python3 .harness/run.py status
```

输出中包含：

```json
{
  "kit_version": "0.3.0",
  "project_version": "0.3.0",
  "source": {
    "repository": "https://github.com/HAOFUYANG/starlink-harness.git",
    "ref": "v0.3.0",
    "commit": "完整的 Git commit 哈希"
  }
}
```

source 随 manifest 一起备份和恢复。直接从本地 checkout 使用 Python 入口升级时，source 为 null，表示此次安装没有由引导脚本提供 Git 来源，避免保留已不准确的远程来源。

安装器仅修改选定项目；下载 checkout 放在临时目录并在成功或失败后清理。普通信号中断会触发清理，SIGKILL 或掉电无法保证清理。下载失败、tag/源码版本不符或前置条件不满足时，目标项目不会被写入。脚本保留底层 Git/Python 的非零退出码，不能把网络失败当作成功。

## 维护者发布步骤（npm）

1. 先 bump 新版本号，并同步 `package.json`、`harnesskit/__init__.py`、`pyproject.toml`、
   `install.sh` 的 `INSTALLER_VERSION`、帮助文本、CHANGELOG.md 与安装文档；测试会校验版本一致。
   不要用同一版本重新发布不同内容。
2. 运行 `npm pack --dry-run` 与 `npm run test:tui`，确认包内包含 `harness.py`、
   `harnesskit/*.py`、`standards/**/*.md`、`assets/`、`scripts/`、`lib/`、`bin/` 与 `tui/`。
3. 在临时环境安装旧版 npm 包 → 初始化临时项目并写入自定义配置/任务 → 安装新包 →
   执行 `starlink-harness upgrade --dry-run` 与正式 upgrade，核对 `protected_unchanged=true`
   和 `status` 无 drift。
4. 发布：先提交并打对应 `vX.Y.Z` tag（避免源码与 npm 包版本不一致），再执行
   `npx -y npm@latest stage publish` 并按 registry 要求完成 `stage approve`（可能需要浏览器 2FA）；
   确认 `npm view starlink-harness version` 为目标版本。普通 `npm publish` 在要求 staged publish
   的 token 下会返回 `E_STAGE_REQUIRED`；发布后如 `@latest` 仍解析到旧版本，使用 `--prefer-online` 或清缓存复核。
5. 通知用户执行 `npm install -g starlink-harness@latest`（npm 12+ 如遇 postinstall 拦截需加
   `--allow-scripts=starlink-harness` 或手动补装 OpenCode 命令/TUI），再在项目目录运行
   `starlink-harness upgrade --tools opencode`。已有项目的 `.harness` 不会因 npm 安装自动变化。

## 维护者发布步骤（Git / install.sh）

1. 保持 install.sh 的 DEFAULT_REPO 与仓库地址一致；fork 发布时改为自己的 OWNER/REPO，并更新 README 安装示例。
2. 更新 `harnesskit/__init__.py`、`package.json`、`pyproject.toml`、install.sh 的 INSTALLER_VERSION 与帮助文本、CHANGELOG.md 和安装文档。测试检查脚本版本与包版本一致。
3. 执行 `sh -n install.sh`、测试套件和 CI；shell 集成测试使用本地 Git 仓库，不会调用远程模型或依赖远程 GitHub 仓库。
4. 检查待发布文件；安装备份和运行日志已通过 .gitignore 排除，不将本机备份作为源码发布。
5. 按团队流程提交、推送，再创建并推送 `v0.3.0` tag。公开地址可访问后验证 raw 安装命令。
6. 发布后保留 tag，不静默重写相同版本。只调整分支开发版本不能替代正式版本发布。

分发使用 Git tag，不依赖 GitHub Release 资产。后续版本沿用上述发布流程；不要将尚未创建的版本 tag 当作可用版本。
