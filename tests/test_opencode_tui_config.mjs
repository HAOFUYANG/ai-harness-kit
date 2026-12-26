import test from "node:test"
import assert from "node:assert/strict"
import { existsSync, mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs"
import { join } from "node:path"
import { tmpdir } from "node:os"
import { createRequire } from "node:module"

const require = createRequire(import.meta.url)
const {
  MARKER,
  installOpencodeCommand,
  installOpencodeTuiPlugin,
  removeOpencodeCommand,
  removeOpencodeTuiPlugin,
  tuiPluginSpec,
} = require("../lib/opencode-command.cjs")

test("adds only our plugin to cli.json and removes it on uninstall", () => {
  const dir = mkdtempSync(join(tmpdir(), "harness-tui-config-"))
  const file = join(dir, "cli.json")
  const env = { OPENCODE_CONFIG_DIR: dir }
  try {
    mkdirSync(dir, { recursive: true })
    writeFileSync(file, JSON.stringify({ theme: { name: "opencode" }, plugins: ["other-plugin"] }, null, 2))
    const first = installOpencodeTuiPlugin({ env })
    assert.equal(first.changed, true)
    let config = JSON.parse(readFileSync(file, "utf8"))
    assert.deepEqual(config.plugins, ["other-plugin", tuiPluginSpec()])
    assert.equal(config.theme.name, "opencode")

    const second = installOpencodeTuiPlugin({ env })
    assert.equal(second.alreadyInstalled, true)
    config = JSON.parse(readFileSync(file, "utf8"))
    assert.deepEqual(config.plugins, ["other-plugin", tuiPluginSpec()])

    const removed = removeOpencodeTuiPlugin({ env })
    assert.equal(removed.changed, true)
    config = JSON.parse(readFileSync(file, "utf8"))
    assert.deepEqual(config.plugins, ["other-plugin"])
  } finally {
    rmSync(dir, { recursive: true, force: true })
  }
})

test("creates cli.json when missing and removes the empty plugins list", () => {
  const dir = mkdtempSync(join(tmpdir(), "harness-tui-config-new-"))
  const file = join(dir, "cli.json")
  const env = { OPENCODE_CONFIG_DIR: dir }
  try {
    installOpencodeTuiPlugin({ env })
    let config = JSON.parse(readFileSync(file, "utf8"))
    assert.equal(config.$schema, "https://opencode.ai/v2/cli.json")
    assert.deepEqual(config.plugins, [tuiPluginSpec()])
    removeOpencodeTuiPlugin({ env })
    config = JSON.parse(readFileSync(file, "utf8"))
    assert.equal("plugins" in config, false)
  } finally {
    rmSync(dir, { recursive: true, force: true })
  }
})

test("does not overwrite a malformed plugins value", () => {
  const dir = mkdtempSync(join(tmpdir(), "harness-tui-config-bad-"))
  const file = join(dir, "cli.json")
  const env = { OPENCODE_CONFIG_DIR: dir }
  try {
    writeFileSync(file, JSON.stringify({ plugins: "not-an-array" }))
    assert.throws(() => installOpencodeTuiPlugin({ env }), /plugins 必须是数组/)
    assert.equal(readFileSync(file, "utf8"), JSON.stringify({ plugins: "not-an-array" }))
  } finally {
    rmSync(dir, { recursive: true, force: true })
  }
})

test("command installer protects non-managed starlink-init.md and refreshes managed copy", () => {
  const dir = mkdtempSync(join(tmpdir(), "harness-command-"))
  const env = { STARLINK_OPENCODE_COMMANDS_DIR: dir }
  const target = join(dir, "starlink-init.md")
  try {
    mkdirSync(dir, { recursive: true })
    writeFileSync(target, "my custom command")
    assert.throws(() => installOpencodeCommand({ env }), /未被 starlink-harness 管理/)
    assert.equal(readFileSync(target, "utf8"), "my custom command")

    writeFileSync(target, `${MARKER}\nold managed command\n`)
    const updated = installOpencodeCommand({ env })
    assert.equal(updated.action, "updated")
    const text = readFileSync(target, "utf8")
    assert.match(text, /starlink-task-quick/)
    assert.doesNotMatch(text, /old managed command/)

    assert.equal(removeOpencodeCommand({ env }), true)
    assert.equal(existsSync(target), false)
    writeFileSync(target, "not managed")
    assert.equal(removeOpencodeCommand({ env, silent: true }), false)
    assert.equal(readFileSync(target, "utf8"), "not managed")
  } finally {
    rmSync(dir, { recursive: true, force: true })
  }
})
