import { existsSync, readFileSync, readdirSync, statSync } from "node:fs"
import { dirname, join, resolve } from "node:path"

export type HarnessTaskSummary = {
  id: string
  title: string
  workflow: string
  status: string
  state?: string
  priority?: string
  owner?: string
  updatedAt?: string
  checkPassed?: boolean
  checkCurrent?: boolean | null
  checkAt?: string
  pendingEvidence: string[]
  requiredEvidence: string[]
  reviewRequired: boolean
  reviewSatisfied: boolean | null
  subtasks: { total: number; collected: number; uncollected: string[] }
  roles: string[]
  skillFiles: string[]
  nextActions: string[]
  nextSteps: string[]
}

export type HarnessBoard = {
  available: boolean
  root?: string
  project?: string
  total?: number
  activeCount?: number
  tasks?: HarnessTaskSummary[]
  error?: string
}

function readJson(file: string): any | undefined {
  try {
    return JSON.parse(readFileSync(file, "utf8"))
  } catch {
    return undefined
  }
}

function asString(value: unknown): string {
  return typeof value === "string" ? value : ""
}

function asStrings(value: unknown): string[] {
  return Array.isArray(value) ? value.filter((item): item is string => typeof item === "string") : []
}

/**
 * Find the nearest .harness directory. Works with Windows drive paths and UNC
 * paths because all operations stay in node:path primitives.
 */
export function findHarnessRoot(start: string | undefined): string | undefined {
  if (!start) return undefined
  let current = resolve(start)
  for (;;) {
    try {
      if (statSync(join(current, ".harness")).isDirectory()) return current
    } catch {
      // Try the parent below.
    }
    const parent = dirname(current)
    if (parent === current) return undefined
    current = parent
  }
}

function indexTasks(root: string): any[] {
  const index = readJson(join(root, ".harness", "tasks", "index.json"))
  if (Array.isArray(index?.tasks)) return index.tasks
  // The derived index is optional; fall back to task.json files so a project
  // whose index has not been rebuilt still gets a useful sidebar.
  try {
    return readdirSync(join(root, ".harness", "tasks"), { withFileTypes: true })
      .filter((entry) => entry.isDirectory())
      .map((entry) => readJson(join(root, ".harness", "tasks", entry.name, "task.json")))
      .filter(Boolean)
  } catch {
    return []
  }
}

function summarize(root: string, entry: any, workflows: Record<string, any>): HarnessTaskSummary {
  const id = asString(entry?.id)
  const task = readJson(join(root, ".harness", "tasks", id, "task.json")) ?? {}
  const auto = readJson(join(root, ".harness", "tasks", id, "progress.auto.json")) ?? {}
  const workflowId = asString(task?.workflow?.id || entry?.kind || entry?.workflow?.id)
  const workflow = workflows[workflowId] ?? {}
  const policy = workflow?.context_policy ?? {}
  const lastCheck = task?.last_check ?? entry?.last_check
  const autoSubs = auto?.subtasks && typeof auto.subtasks === "object" ? auto.subtasks : {}
  const subNames = Object.keys(task?.subtasks && typeof task.subtasks === "object" ? task.subtasks : {})
  return {
    id,
    title: asString(task.title || entry.title) || id,
    workflow: workflowId || "unknown",
    status: asString(task.status || entry.status) || "unknown",
    state: asString(auto.state) || undefined,
    priority: asString(task.priority || entry.priority) || undefined,
    owner: asString(task.owner || entry.owner) || undefined,
    updatedAt: asString(task.updated_at || entry.updated_at) || undefined,
    checkPassed: typeof lastCheck?.passed === "boolean" ? lastCheck.passed : undefined,
    checkCurrent: typeof auto.check_is_current === "boolean" ? auto.check_is_current : null,
    checkAt: asString(lastCheck?.at) || undefined,
    pendingEvidence: asStrings(auto.pending_evidence),
    requiredEvidence: asStrings(policy.required_evidence),
    reviewRequired: typeof auto.review_required === "boolean"
      ? auto.review_required
      : Boolean(workflow?.subagent_policy?.review_required),
    reviewSatisfied: typeof auto.review_satisfied === "boolean" ? auto.review_satisfied : null,
    subtasks: {
      total: typeof autoSubs.total === "number" ? autoSubs.total : subNames.length,
      collected: typeof autoSubs.collected === "number" ? autoSubs.collected : 0,
      uncollected: asStrings(autoSubs.uncollected),
    },
    roles: asStrings(workflow?.roles),
    skillFiles: asStrings(workflow?.skill_files),
    nextActions: asStrings(auto.next_actions),
    nextSteps: asStrings(auto.next_steps),
  }
}

/**
 * Read a small, read-only projection of the project Harness state for the TUI.
 * It never invokes a model, Python, git, sqlite, a network service or a shell.
 */
export function readHarnessBoard(start: string | undefined): HarnessBoard {
  const root = findHarnessRoot(start)
  if (!root) return { available: false }
  try {
    const profile = readJson(join(root, ".harness", "profile.json")) ?? {}
    const workflowIndex = readJson(join(root, ".harness", "workflows", "index.json")) ?? {}
    const workflows = workflowIndex.workflows && typeof workflowIndex.workflows === "object"
      ? workflowIndex.workflows
      : {}
    const entries = indexTasks(root)
    const all = entries
      .filter((entry) => entry && typeof entry === "object" && asString(entry.id))
      .map((entry) => summarize(root, entry, workflows))
      .sort((a, b) => (b.updatedAt ?? "").localeCompare(a.updatedAt ?? ""))
    const active = all.filter((task) => task.status !== "done")
    return {
      available: true,
      root,
      project: asString(profile?.project?.name) || root,
      total: all.length,
      activeCount: active.length,
      tasks: active.slice(0, 3),
    }
  } catch (error) {
    return {
      available: true,
      root,
      error: error instanceof Error ? error.message : String(error),
    }
  }
}

export function boardAsText(board: HarnessBoard): string {
  if (!board.available) {
    return "当前目录没有 .harness。可运行 /starlink-init 初始化 Harness。"
  }
  const lines = [`项目：${board.project ?? board.root ?? ""}`, `任务：${board.activeCount ?? 0} 个未完成 / 共 ${board.total ?? 0} 个`]
  if (board.error) lines.push(`读取失败：${board.error}`)
  for (const task of board.tasks ?? []) {
    lines.push("")
    lines.push(`${task.id} · ${task.title}`)
    lines.push(`  ${task.workflow} · ${task.status}${task.state && task.state !== task.status ? ` / ${task.state}` : ""}`)
    if (task.checkPassed === undefined) {
      lines.push("  check: 尚未运行")
    } else if (task.checkPassed === false) {
      lines.push("  check: 失败")
    } else if (task.checkCurrent === false) {
      lines.push("  check: 已过期")
    } else {
      lines.push("  check: 通过且当前")
    }
    if (task.pendingEvidence.length > 0) lines.push(`  待补证据: ${task.pendingEvidence.join(", ")}`)
    if (task.reviewRequired) lines.push(`  独立审查: ${task.reviewSatisfied ? "已完成" : "未完成"}`)
    if (task.nextActions.length > 0) lines.push(`  下一步: ${task.nextActions.join("；")}`)
  }
  if ((board.tasks ?? []).length === 0) lines.push("尚无任务。可用 /starlink-task 或 /harness-quick 创建。")
  return lines.join("\n")
}
