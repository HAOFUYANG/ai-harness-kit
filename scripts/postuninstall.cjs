'use strict';

const {
  removeOpencodeCommand,
  removeOpencodeTuiPlugin,
} = require('../lib/opencode-command.cjs');

const isGlobal = process.env.npm_config_global === 'true' || process.env.npm_config_global === '1';
if (!isGlobal) process.exit(0);

try {
  const removed = removeOpencodeCommand({ silent: true });
  if (removed) {
    console.log('[starlink-harness] 已移除本包管理的 OpenCode 全局 /starlink-init 命令。');
  }
} catch (error) {
  console.warn(`[starlink-harness] 无法移除 OpenCode 全局命令：${error.message}`);
}

try {
  const removed = removeOpencodeTuiPlugin();
  if (removed.changed) {
    console.log('[starlink-harness] 已从 OpenCode TUI 配置移除 starlink-harness。');
  }
} catch (error) {
  console.warn(`[starlink-harness] 无法移除 OpenCode TUI 配置：${error.message}`);
  console.warn('[starlink-harness] 可手动运行：starlink-harness uninstall-opencode-tui（如 CLI 仍可用）');
}
