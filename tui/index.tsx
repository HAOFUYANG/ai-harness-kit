/** @jsxImportSource @opentui/solid */
import { For, Show, createEffect, createSignal, onCleanup } from "solid-js"
import { boardAsText, readHarnessBoard, type HarnessBoard, type HarnessTaskSummary } from "./board.js"
import { readSessionUsage, usageText, type SessionUsage } from "./session-usage.js"
import { appendFileSync } from "node:fs"

type HostContext = any

function debug(message: string) {
  if (!process.env.STARLINK_TUI_DEBUG_FILE) return
  try {
    appendFileSync(process.env.STARLINK_TUI_DEBUG_FILE, `${new Date().toISOString()} ${message}\n`)
  } catch {
    // Diagnostics must never prevent the sidebar from loading.
  }
}

function currentDirectory(context: HostContext, sessionID?: string): string {
  try {
    const session = sessionID ? context.data.session.get(sessionID) : undefined
    const directory = session?.location?.directory
    if (directory) return directory
  } catch {
    // Fall through to the location context below.
  }
  try {
    if (context.location?.directory) return context.location.directory
  } catch {
    // Keep looking.
  }
  try {
    const directory = context.data.location.default?.()?.directory
    if (directory) return directory
  } catch {
    // Ignore unavailable host helpers.
  }
  return process.cwd()
}

function checkLabel(task: HarnessTaskSummary): string {
  if (task.checkPassed === undefined) return "check --"
  if (task.checkPassed === false) return "check failed"
  if (task.checkCurrent === false) return "check STALE"
  if (task.checkCurrent === true) return "check current"
  return "check passed"
}

function taskText(task: HarnessTaskSummary): string {
  const lines = [
    task.id,
    task.title,
    `${task.workflow} · ${task.status}${task.state && task.state !== task.status ? ` / ${task.state}` : ""}`,
    `${checkLabel(task)}${task.checkAt ? ` · ${task.checkAt.slice(0, 16).replace("T", " ")}` : ""}`,
  ]
  if (task.roles.length > 0) lines.push(`roles: ${task.roles.join(", ")}`)
  if (task.pendingEvidence.length > 0) lines.push(`evidence pending: ${task.pendingEvidence.join(", ")}`)
  if (task.reviewRequired && task.reviewSatisfied === false) lines.push("review pending")
  if (task.subtasks.total > 0) lines.push(`subtasks: ${task.subtasks.collected}/${task.subtasks.total} collected`)
  if (task.skillFiles.length > 0) lines.push(`skills: ${task.skillFiles.map((path) => path.split(/[\\/]/).pop()).join(", ")}`)
  if (task.nextActions.length > 0) lines.push(`next: ${task.nextActions[0]}`)
  return lines.join("\n")
}

function HarnessTask(props: { task: HarnessTaskSummary; context: HostContext }) {
  const task = () => props.task
  debug(`render task ${task().id}`)
  return (
    <box flexDirection="column">
      <text fg={props.context.theme?.text?.base ?? "white"}>{taskText(task())}</text>
      <text fg={props.context.theme?.text?.muted ?? "gray"}> </text>
    </box>
  )
}

function HarnessSidebar(props: { sessionID?: string; context: HostContext }) {
  const context = props.context
  debug(`render sidebar ${props.sessionID ?? ""}`)
  const [board, setBoard] = createSignal<HarnessBoard | null>(null)
  const [usage, setUsage] = createSignal<SessionUsage | undefined>(undefined)
  const muted = () => context.theme?.text?.muted ?? "gray"
  const success = () => context.theme?.text?.feedback?.success?.base ?? "green"
  const base = () => context.theme?.text?.base ?? "white"

  const refresh = () => {
    const directory = currentDirectory(context, props.sessionID)
    const next = readHarnessBoard(directory)
    debug(`refresh directory=${directory} available=${next.available} tasks=${next.tasks?.length ?? 0} error=${next.error ?? ""}`)
    setBoard(next)
    setUsage(readSessionUsage(context, props.sessionID ?? ""))
  }

  createEffect(() => {
    props.sessionID
    refresh()
    const timer = setInterval(refresh, 3000)
    onCleanup(() => clearInterval(timer))
  })

  return (
    <Show when={board()?.available}>
      <box flexDirection="column">
        <text fg={muted()} wrapMode="none">{"─".repeat(48)}</text>
        <text fg={success()}>HARNESS</text>
        <text fg={base()}>{board()?.project ?? "project"}</text>
        <text fg={muted()}>{`${board()?.activeCount ?? 0} active · ${board()?.total ?? 0} total`}</text>
        <Show when={board()?.error}>
          <text fg={context.theme?.text?.feedback?.error?.base ?? "red"}>{`read error: ${board()?.error}`}</text>
        </Show>
        <For each={board()?.tasks ?? []}>{(task) => <HarnessTask task={task} context={context} />}</For>
        <Show when={(board()?.tasks ?? []).length === 0}>
          <text fg={muted()}>No active tasks. Start with /starlink-task or /harness-quick.</text>
        </Show>
        <Show when={usage()}>
          <box flexDirection="column">
            <text fg={muted()}>CONTEXT</text>
            <text fg={base()}>{usageText(usage()!)}</text>
          </box>
        </Show>
        <text fg={muted()} wrapMode="none">{"─".repeat(48)}</text>
        <text fg={muted()}>/harness-status</text>
      </box>
    </Show>
  )
}

export function setupHarnessTui(context: HostContext) {
  debug("setup")
  const disposeSlot = context.ui.slot({
    prepend: "sidebar.content",
    render: (input: any) => <HarnessSidebar context={context} sessionID={input.sessionID} />,
  })
  const disposeLayer = context.keymap.layer(() => ({
    mode: "global",
    commands: [
      {
        id: "starlink-harness.status",
        title: "Harness: status",
        description: "Show the current Harness task and evidence state",
        group: "Harness",
        palette: true,
        slash: { name: "harness-status" },
        run: () => {
          const directory = currentDirectory(context)
          const text = boardAsText(readHarnessBoard(directory))
          void context.ui.dialog.alert({ title: "Harness status", message: text })
        },
      },
    ],
  }))
  return () => {
    try {
      disposeSlot?.()
    } catch {
      // Host may already have disposed its registries.
    }
    try {
      disposeLayer?.()
    } catch {
      // Host may already have disposed its registries.
    }
  }
}

export default {
  id: "starlink.harness",
  setup: setupHarnessTui,
}
