'use strict';

const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const MARKER = '<!-- starlink-harness:managed -->';

function opencodeCommandsDir(env = process.env) {
  if (env.STARLINK_OPENCODE_COMMANDS_DIR) {
    return path.resolve(env.STARLINK_OPENCODE_COMMANDS_DIR);
  }
  if (env.OPENCODE_CONFIG_DIR) {
    return path.join(path.resolve(env.OPENCODE_CONFIG_DIR), 'commands');
  }
  const configHome = env.XDG_CONFIG_HOME
    ? path.resolve(env.XDG_CONFIG_HOME)
    : path.join(os.homedir(), '.config');
  return path.join(configHome, 'opencode', 'commands');
}

function commandTemplatePath() {
  return path.join(__dirname, '..', 'assets', 'opencode', 'commands', 'starlink-init.md');
}

function commandPath(env = process.env) {
  return path.join(opencodeCommandsDir(env), 'starlink-init.md');
}

function installOpencodeCommand({ force = false, dir, env = process.env } = {}) {
  const target = dir
    ? path.join(path.resolve(dir), 'starlink-init.md')
    : commandPath(env);
  const content = fs.readFileSync(commandTemplatePath(), 'utf8');
  let current = null;
  try {
    current = fs.readFileSync(target, 'utf8');
  } catch (error) {
    if (error.code !== 'ENOENT') {
      throw error;
    }
  }

  if (current !== null && !current.includes(MARKER) && !force) {
    throw new Error(
      `已有未被 starlink-harness 管理的 ${target}；为避免覆盖用户文件，未写入。` +
      '确认后可用 starlink-harness install-opencode-command --force 替换。'
    );
  }

  fs.mkdirSync(path.dirname(target), { recursive: true });
  fs.writeFileSync(target, content, 'utf8');
  return { path: target, changed: current !== content, action: current === null ? 'created' : 'updated' };
}

function removeOpencodeCommand({ dir, env = process.env, silent = false } = {}) {
  const target = dir
    ? path.join(path.resolve(dir), 'starlink-init.md')
    : commandPath(env);
  try {
    const current = fs.readFileSync(target, 'utf8');
    if (!current.includes(MARKER)) {
      if (!silent) {
        console.warn(`[starlink-harness] 保留非本包管理的文件：${target}`);
      }
      return false;
    }
    fs.unlinkSync(target);
    return true;
  } catch (error) {
    if (error.code === 'ENOENT') {
      return false;
    }
    throw error;
  }
}

module.exports = {
  MARKER,
  opencodeCommandsDir,
  commandPath,
  commandTemplatePath,
  installOpencodeCommand,
  removeOpencodeCommand,
};
