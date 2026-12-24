'use strict';

const { removeOpencodeCommand } = require('../lib/opencode-command.cjs');

try {
  const removed = removeOpencodeCommand({ silent: true });
  if (removed) {
    console.log('[starlink-harness] 已移除本包管理的 OpenCode 全局 /starlink-init 命令。');
  }
} catch (error) {
  console.warn(`[starlink-harness] 无法移除 OpenCode 全局命令：${error.message}`);
  console.warn('[starlink-harness] 可手动运行：starlink-harness uninstall-opencode-command（如 CLI 仍可用）');
}
