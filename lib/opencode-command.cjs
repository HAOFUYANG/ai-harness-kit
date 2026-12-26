'use strict';

const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const MARKER = '<!-- starlink-harness:managed -->';
const PACKAGE_ROOT = path.resolve(__dirname, '..');

function tuiPluginSpec() {
  // OpenCode's TUI plugin loader accepts an absolute package directory. Use
  // forward slashes on Windows as the OpenCode docs do; Node and OpenCode both
  // accept this form. A local tarball install is therefore usable before the
  // package is available from the npm registry.
  return PACKAGE_ROOT.split(path.sep).join('/');
}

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

function opencodeConfigDir(env = process.env) {
  if (env.OPENCODE_CONFIG_DIR) {
    return path.resolve(env.OPENCODE_CONFIG_DIR);
  }
  const configHome = env.XDG_CONFIG_HOME
    ? path.resolve(env.XDG_CONFIG_HOME)
    : path.join(os.homedir(), '.config');
  return path.join(configHome, 'opencode');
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

function opencodeCliConfigPath(env = process.env) {
  return path.join(opencodeConfigDir(env), 'cli.json');
}

function readCliConfig(file) {
  if (!fs.existsSync(file)) {
    return { $schema: 'https://opencode.ai/v2/cli.json' };
  }
  try {
    const value = JSON.parse(fs.readFileSync(file, 'utf8'));
    if (!value || typeof value !== 'object' || Array.isArray(value)) {
      throw new Error('根必须是 JSON 对象');
    }
    return value;
  } catch (error) {
    throw new Error(`无法解析 ${file}：${error.message}`);
  }
}

function isOurTuiPlugin(entry, packageRoot = PACKAGE_ROOT) {
  const root = path.resolve(packageRoot).split(path.sep).join('/').replace(/\/+$/, '');
  if (typeof entry === 'string') {
    const value = entry.split(/[\\/]+/).join('/').replace(/\/+$/, '');
    if (value === 'starlink-harness' || value.endsWith('/starlink-harness')) return true;
    if (process.platform === 'win32') return value.toLowerCase() === root.toLowerCase();
    return value === root;
  }
  if (entry && typeof entry === 'object' && typeof entry.package === 'string') {
    return isOurTuiPlugin(entry.package, packageRoot);
  }
  return false;
}

function installOpencodeTuiPlugin({ env = process.env } = {}) {
  const file = opencodeCliConfigPath(env);
  const data = readCliConfig(file);
  if (data.plugins !== undefined && !Array.isArray(data.plugins)) {
    throw new Error(`无法修改 ${file}：plugins 必须是数组`);
  }
  const plugins = Array.isArray(data.plugins) ? data.plugins : [];
  const spec = tuiPluginSpec();
  const own = plugins.filter((entry) => isOurTuiPlugin(entry));
  const already = own.length === 1 && own[0] === spec;
  let next = data;
  if (!already) {
    const kept = plugins.filter((entry) => !isOurTuiPlugin(entry));
    next = { ...data, plugins: [...kept, spec] };
    fs.mkdirSync(path.dirname(file), { recursive: true });
    fs.writeFileSync(file, JSON.stringify(next, null, 2) + '\n', 'utf8');
  }
  return { path: file, changed: !already, alreadyInstalled: already, spec };
}

function removeOpencodeTuiPlugin({ env = process.env } = {}) {
  const file = opencodeCliConfigPath(env);
  if (!fs.existsSync(file)) return { path: file, changed: false };
  const data = readCliConfig(file);
  if (data.plugins !== undefined && !Array.isArray(data.plugins)) {
    throw new Error(`无法修改 ${file}：plugins 必须是数组`);
  }
  if (!Array.isArray(data.plugins)) return { path: file, changed: false };
  const plugins = data.plugins.filter((entry) => !isOurTuiPlugin(entry));
  if (plugins.length === data.plugins.length) return { path: file, changed: false };
  if (plugins.length === 0) delete data.plugins;
  else data.plugins = plugins;
  fs.writeFileSync(file, JSON.stringify(data, null, 2) + '\n', 'utf8');
  return { path: file, changed: true };
}

module.exports = {
  MARKER,
  opencodeConfigDir,
  opencodeCommandsDir,
  commandPath,
  commandTemplatePath,
  installOpencodeCommand,
  removeOpencodeCommand,
  opencodeCliConfigPath,
  tuiPluginSpec,
  installOpencodeTuiPlugin,
  removeOpencodeTuiPlugin,
};
