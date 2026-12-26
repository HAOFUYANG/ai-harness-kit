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

function walkTaskFiles(root: string, folder: string, out: any[] = []): any[] {
  let entries: any[]
  try {
    entries = readdirSync(folder, { withFileTypes: true })
  } catch {
    return out
  }
  for (const entry of entries) {
    if (!entry.isDirectory()) continue
    const path = join(folder, entry.name)
    const task = readJson(join(path, "task.json"))
    if (task && typeof task === "object" && asString(task.id)) out.push(task)
    walkTaskFiles(root, path, out)
  }
  return out
}

function taskFolder(root: string, id: string): string {
  return join(root, ".harness", "tasks", ...id.split("/").filter(Boolean))
}

function indexTasks(root: string): any[] {
  const index = readJson(join(root, ".harness", "tasks", "index.json"))
  if (Array.isArray(index?.tasks)) return index.tasks
  // The derived index is optional; fall back to task.json files (including
  // branch sub-directories) so a project whose index is stale still works.
  return walkTaskFiles(root, join(root, ".harness", "tasks"))
}

function summarize(root: string, entry: any, workflows: Record<string, any>): HarnessTaskSummary {
  const id = asString(entry?.id)
  const folder = taskFolder(root, id)
  const task = readJson(join(folder, "task.json")) ?? {}
  const auto = readJson(join(folder, "progress.auto.json")) ?? {}
  const workflowId = asString(task?.workflow?.id || entry?.kind || entry?.workflow?.id)
  const workflow = workflows[workflowId] ?? {}
  const policy = workflow?.context_policy ?? {}
  const lastCheck = task?.last_check ?? entry?.last_check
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
    requiredEvidence: asStrings(workflow?.required_evidence ?? policy.required_evidence),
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
    if (task.nextActions.length > 0) lines.push(`  下一步: ${task.nextActions.join("；")}`)
  }
  if ((board.tasks ?? []).length === 0) lines.push("尚无任务。可用 /starlink-task-quick 或 /starlink-task-complex 创建。")
  return lines.join("\n")
}
