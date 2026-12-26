'use strict';

const {
  commandPath,
  installOpencodeCommand,
  installOpencodeTuiPlugin,
} = require('../lib/opencode-command.cjs');

const isGlobal = process.env.npm_config_global === 'true' || process.env.npm_config_global === '1';
const forced = process.env.STARLINK_INSTALL_OPENCODE_COMMAND === '1';

if (!isGlobal && !forced) {
  console.log('[starlink-harness] 本地安装：未自动写入全局 OpenCode 配置。');
  console.log('[starlink-harness] 如需全局命令，请运行：starlink-harness install-opencode-command');
  console.log('[starlink-harness] 如需状态侧边栏，请运行：starlink-harness install-opencode-tui');
  process.exit(0);
}

try {
  const result = installOpencodeCommand();
  console.log(`[starlink-harness] 已写入 OpenCode 全局命令：${result.path}`);
  console.log('[starlink-harness] 重新加载/重启 OpenCode 后，在任意项目输入 /starlink-init 即可初始化。');
} catch (error) {
  console.warn(`[starlink-harness] 无法安装 OpenCode 全局命令：${error.message}`);
  console.warn('[starlink-harness] 请运行：starlink-harness install-opencode-command');
  console.warn(`[starlink-harness] 目标路径通常是：${commandPath()}`);
}

if (process.env.STARLINK_NO_TUI !== '1') {
  try {
    const result = installOpencodeTuiPlugin();
    console.log(`[starlink-harness] 已启用 OpenCode TUI 插件：${result.path}`);
    console.log('[starlink-harness] 重新加载/重启 OpenCode 后会显示 HARNESS 状态；如果不需要，运行 starlink-harness uninstall-opencode-tui。');
  } catch (error) {
    console.warn(`[starlink-harness] 无法启用 OpenCode TUI 插件：${error.message}`);
    console.warn('[starlink-harness] 请运行：starlink-harness install-opencode-tui');
  }
}

// npm 全局安装已经成功；辅助配置失败时提示用户显式重试，不让 postinstall 掩盖安装结果。
process.exit(0);
