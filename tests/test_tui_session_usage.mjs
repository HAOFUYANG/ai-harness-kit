import test from "node:test"
import assert from "node:assert/strict"
import { readSessionUsage, usageText } from "../tui/session-usage.ts"

test("reads token usage, context limit and cost from host APIs", () => {
  const messages = [
    { type: "assistant", tokens: { input: 999, output: 1 }, model: { providerID: "p", id: "m" }, cost: 9 },
    {
      type: "assistant",
      tokens: { input: 100, output: 50, reasoning: 10, cache: { read: 20, write: 5 } },
      model: { providerID: "p", id: "m" },
      cost: 0.05,
    },
    { type: "user" },
  ]
  const session = { cost: 0.3, location: { directory: "/project" } }
  const context = {
    location: { directory: "/project" },
    data: {
      session: {
        message: { list: (id) => (id === "s1" ? messages : []) },
        get: (id) => (id === "s1" ? session : undefined),
      },
      location: {
        model: { list: () => [{ providerID: "p", id: "m", limit: { context: 1000 } }] },
      },
    },
  }
  const usage = readSessionUsage(context, "s1")
  assert.deepEqual(usage, { tokens: 185, limit: 1000, percent: 19, cost: 0.3 })
  assert.equal(usageText(usage), "185 tokens · 19% of 1.0k · $0.30")
  assert.equal(readSessionUsage(context, "missing"), undefined)
})

test("cost falls back to assistant message costs and missing model limit stays optional", () => {
  const messages = [
    { type: "assistant", tokens: { input: 1, output: 2 }, cost: 0.2 },
    { type: "assistant", tokens: { input: 1, output: 3 }, cost: 0.3 },
  ]
  const context = {
    data: {
      session: { message: { list: () => messages }, get: () => ({ cost: 0 }) },
      location: { model: { list: () => [] } },
    },
  }
  const usage = readSessionUsage(context, "s2")
  assert.equal(usage.limit, 0)
  assert.equal(usage.percent, 0)
  assert.equal(usage.cost, 0.5)
  assert.equal(usageText(usage), "4 tokens · $0.50")
})
