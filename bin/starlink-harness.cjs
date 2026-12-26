#!/usr/bin/env node
'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const {
  commandPath,
  installOpencodeCommand,
  removeOpencodeCommand,
  installOpencodeTuiPlugin,
  removeOpencodeTuiPlugin,
} = require('../lib/opencode-command.cjs');

const PACKAGE_ROOT = path.resolve(__dirname, '..');
const HARNESS = path.join(PACKAGE_ROOT, 'harness.py');
const pkg = JSON.parse(fs.readFileSync(path.join(PACKAGE_ROOT, 'package.json'), 'utf8'));

function usage() {
  process.stdout.write(`starlink-harness ${pkg.version}

用法：
  starlink-harness init [--tools opencode]         初始化当前项目
  starlink-harness upgrade [--tools opencode]      升级当前项目 .harness（先备份并保留存量配置）
  starlink-harness <harness.py 子命令> ...         透传给 Harness Python CLI
  starlink-harness install-opencode-command        安装全局 OpenCode /starlink-init
  starlink-harness uninstall-opencode-command      移除本包管理的全局命令
  starlink-harness install-opencode-tui            启用本包的 OpenCode Harness 状态侧边栏
  starlink-harness uninstall-opencode-tui          停用本包的 OpenCode 状态侧边栏
  starlink-harness uninstall-opencode              清理本包写入的 OpenCode 命令和 TUI 配置
  starlink-harness opencode-command-path           显示将写入的全局命令路径

安装：
  npm install -g ${pkg.name}
  然后在任一项目运行 OpenCode，输入 /starlink-init

运行需要 Python 3.10+；可用 STARLINK_PYTHON 或 HARNESS_PYTHON 指定解释器。
`);
}

function fail(message) {
  process.stderr.write(`starlink-harness: ${message}\n`);
  process.exit(1);
}

function parseInstallArgs(args) {
  const result = { force: false, dir: undefined, help: false };
  for (let i = 0; i < args.length; i += 1) {
    const arg = args[i];
    if (arg === '--force' || arg === '-f') {
      result.force = true;
    } else if (arg === '--dir') {
      if (!args[i + 1]) fail('--dir 需要一个目录');
      result.dir = args[++i];
    } else if (arg.startsWith('--dir=')) {
      result.dir = arg.slice('--dir='.length);
    } else if (arg === '--help' || arg === '-h') {
      result.help = true;
    } else {
      fail(`未知参数：${arg}`);
    }
  }
  return result;
}

function runInstallCommand(args) {
  const parsed = parseInstallArgs(args);
  if (parsed.help) {
    process.stdout.write('starlink-harness install-opencode-command [--force] [--dir DIR]\n');
    return 0;
  }
  try {
    const result = installOpencodeCommand({ force: parsed.force, dir: parsed.dir });
    process.stdout.write(`已写入 OpenCode 全局命令：${result.path}\n`);
    process.stdout.write('重新打开或重新加载 OpenCode 后，在任意项目输入 /starlink-init 即可。\n');
    return 0;
  } catch (error) {
    process.stderr.write(`starlink-harness: ${error.message}\n`);
    return 1;
  }
}

function runUninstallCommand(args) {
  const parsed = parseInstallArgs(args);
  if (parsed.help) {
    process.stdout.write('starlink-harness uninstall-opencode-command [--dir DIR]\n');
    return 0;
  }
  try {
    const removed = removeOpencodeCommand({ dir: parsed.dir, silent: true });
    process.stdout.write(removed ? '已移除 starlink-init 全局命令。\n' : '没有找到本包管理的 starlink-init 全局命令。\n');
    return 0;
  } catch (error) {
    process.stderr.write(`starlink-harness: ${error.message}\n`);
    return 1;
  }
}

function runInstallTui(args) {
  if (args.includes('--help') || args.includes('-h')) {
    process.stdout.write('starlink-harness install-opencode-tui\n');
    return 0;
  }
  if (args.length > 0) fail(`未知参数：${args[0]}`);
  try {
    const result = installOpencodeTuiPlugin();
    const state = result.alreadyInstalled ? '已启用' : '已写入';
    process.stdout.write(`${state} OpenCode TUI 插件：${result.path}\n`);
    if (result.changed) process.stdout.write('重新加载或重启 OpenCode 后，侧边栏会出现 HARNESS 状态。\n');
    return 0;
  } catch (error) {
    process.stderr.write(`starlink-harness: ${error.message}\n`);
    return 1;
  }
}

function runUninstallTui(args) {
  if (args.includes('--help') || args.includes('-h')) {
    process.stdout.write('starlink-harness uninstall-opencode-tui\n');
    return 0;
  }
  if (args.length > 0) fail(`未知参数：${args[0]}`);
  try {
    const result = removeOpencodeTuiPlugin();
    process.stdout.write(result.changed ? '已从 OpenCode TUI 配置移除 starlink-harness。\n' : 'OpenCode TUI 配置中没有 starlink-harness。\n');
    return 0;
  } catch (error) {
    process.stderr.write(`starlink-harness: ${error.message}\n`);
    return 1;
  }
}

function runUninstallOpenCode(args) {
  if (args.includes('--help') || args.includes('-h')) {
    process.stdout.write('starlink-harness uninstall-opencode\n');
    return 0;
  }
  if (args.length > 0) fail(`未知参数：${args[0]}`);
  let ok = true;
  try {
    const commandRemoved = removeOpencodeCommand({ silent: true });
    const tuiRemoved = removeOpencodeTuiPlugin();
    if (commandRemoved || tuiRemoved.changed) {
      process.stdout.write('已清理本包写入的 OpenCode 命令和 TUI 配置。\n');
    } else {
      process.stdout.write('没有找到本包写入的 OpenCode 配置。\n');
    }
  } catch (error) {
    ok = false;
    process.stderr.write(`starlink-harness: ${error.message}\n`);
  }
  return ok ? 0 : 1;
}

function pythonCandidates() {
  const candidates = [];
  if (process.env.STARLINK_PYTHON) {
    candidates.push({ command: process.env.STARLINK_PYTHON, prefix: [] });
  }
  if (process.env.HARNESS_PYTHON) {
    candidates.push({ command: process.env.HARNESS_PYTHON, prefix: [] });
  }
  if (process.platform === 'win32') {
    candidates.push({ command: 'py', prefix: ['-3'] });
  }
  candidates.push({ command: 'python3', prefix: [] });
  candidates.push({ command: 'python', prefix: [] });
  return candidates;
}

function findPython() {
  for (const candidate of pythonCandidates()) {
    const probe = spawnSync(
      candidate.command,
      [...candidate.prefix, '-c', 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)'],
      { stdio: 'ignore' },
    );
    if (!probe.error && probe.status === 0) {
      return candidate;
    }
  }
  return null;
}

function runHarness(args) {
  if (!fs.existsSync(HARNESS)) {
    fail(`找不到 Harness 入口：${HARNESS}`);
  }
  const python = findPython();
  if (!python) {
    fail('找不到 Python 3.10+。请安装 Python，或设置 STARLINK_PYTHON=/path/to/python3 后重试。');
  }
  const result = spawnSync(python.command, [...python.prefix, HARNESS, ...args], {
    cwd: process.cwd(),
    env: process.env,
    stdio: 'inherit',
  });
  if (result.error) {
    fail(`无法启动 Python：${result.error.message}`);
  }
  if (result.signal) {
    process.kill(process.pid, result.signal);
    return 1;
  }
  return result.status === null ? 1 : result.status;
}

const args = process.argv.slice(2);
const first = args[0];

if (!first || first === '--help' || first === '-h' || first === 'help') {
  usage();
  process.exit(0);
}

if (first === 'install-opencode-command') {
  process.exit(runInstallCommand(args.slice(1)));
}

if (first === 'uninstall-opencode-command') {
  process.exit(runUninstallCommand(args.slice(1)));
}

if (first === 'install-opencode-tui') {
  process.exit(runInstallTui(args.slice(1)));
}

if (first === 'uninstall-opencode-tui') {
  process.exit(runUninstallTui(args.slice(1)));
}

if (first === 'uninstall-opencode') {
  process.exit(runUninstallOpenCode(args.slice(1)));
}

if (first === 'opencode-command-path') {
  process.stdout.write(`${commandPath()}\n`);
  process.exit(0);
}

if (first === '--npm-version') {
  process.stdout.write(`${pkg.version}\n`);
  process.exit(0);
}

process.exit(runHarness(args));
