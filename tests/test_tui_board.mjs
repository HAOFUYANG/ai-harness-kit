import test from "node:test"
import assert from "node:assert/strict"
import { mkdtempSync, mkdirSync, rmSync, writeFileSync } from "node:fs"
import { join } from "node:path"
import { tmpdir } from "node:os"
import { boardAsText, findHarnessRoot, readHarnessBoard } from "../tui/board.ts"

function json(path, value) {
  writeFileSync(path, JSON.stringify(value))
}

test("board reads active Harness tasks without invoking Python or shell", () => {
  const root = mkdtempSync(join(tmpdir(), "harness-tui-board-"))
  try {
    mkdirSync(join(root, ".harness", "tasks", "t1"), { recursive: true })
    mkdirSync(join(root, ".harness", "workflows"), { recursive: true })
    mkdirSync(join(root, "src", "nested"), { recursive: true })
    json(join(root, ".harness", "profile.json"), { project: { name: "example" } })
    json(join(root, ".harness", "workflows", "index.json"), {
      workflows: {
        "starlink-task": {
          roles: ["lead", "developer", "qa", "reviewer"],
          skill_files: [".harness/skills/starlink-task/SKILL.md"],
          context_policy: { required_evidence: ["implementation", "verification"] },
          subagent_policy: { review_required: true },
        },
      },
    })
    json(join(root, ".harness", "tasks", "index.json"), {
      tasks: [
        { id: "t1", title: "first", kind: "starlink-task", status: "in_progress", updated_at: "2027-01-02T00:00:00Z" },
        { id: "t0", title: "done", kind: "quick", status: "done", updated_at: "2027-01-01T00:00:00Z" },
      ],
    })
    json(join(root, ".harness", "tasks", "t1", "task.json"), {
      id: "t1", title: "first", status: "in_progress", priority: "high",
      workflow: { id: "starlink-task" },
      last_check: { passed: true, at: "2027-01-02T00:01:00Z" },
    })
    json(join(root, ".harness", "tasks", "t1", "progress.auto.json"), {
      state: "in_progress", check_is_current: false, pending_evidence: ["verification"],
      review_required: true, review_satisfied: false,
      subtasks: { total: 1, collected: 0, uncollected: ["s1"] },
      next_actions: ["run check"],
    })
    mkdirSync(join(root, ".harness", "tasks", "t0"), { recursive: true })
    json(join(root, ".harness", "tasks", "t0", "task.json"), { id: "t0", status: "done" })

    assert.equal(findHarnessRoot(join(root, "src", "nested")), root)
    const board = readHarnessBoard(join(root, "src", "nested"))
    assert.equal(board.available, true)
    assert.equal(board.project, "example")
    assert.equal(board.total, 2)
    assert.equal(board.activeCount, 1)
    assert.equal(board.tasks.length, 1)
    assert.equal(board.tasks[0].id, "t1")
    assert.equal(board.tasks[0].checkCurrent, false)
    assert.deepEqual(board.tasks[0].pendingEvidence, ["verification"])
    assert.equal(board.tasks[0].reviewRequired, true)
    assert.equal(board.tasks[0].reviewSatisfied, false)
    assert.match(boardAsText(board), /check: 已过期/)
  } finally {
    rmSync(root, { recursive: true, force: true })
  }
})

test("board is a no-op outside a Harness project", () => {
  const root = mkdtempSync(join(tmpdir(), "harness-tui-empty-"))
  try {
    assert.deepEqual(readHarnessBoard(root), { available: false })
    assert.match(boardAsText({ available: false }), /\.harness|starlink-init/)
  } finally {
    rmSync(root, { recursive: true, force: true })
  }
})
