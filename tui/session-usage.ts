type HostContext = any

export type SessionUsage = {
  tokens: number
  limit: number
  percent: number
  cost: number
}

function number(value: unknown): number {
  return typeof value === "number" && Number.isFinite(value) ? value : 0
}

function compact(value: number): string {
  if (!Number.isFinite(value) || value <= 0) return "0"
  if (value >= 1_000_000) return `${(value / 1_000_000).toFixed(1)}m`
  if (value >= 1_000) return `${(value / 1_000).toFixed(1)}k`
  return String(Math.round(value))
}

export function usageText(value: SessionUsage): string {
  const percent = value.limit > 0 ? ` · ${value.percent}% of ${compact(value.limit)}` : ""
  const cost = value.cost > 0 ? ` · $${value.cost.toFixed(2)}` : ""
  return `${compact(value.tokens)} tokens${percent}${cost}`
}

/** Read only the host's existing session API; never read OpenCode's sqlite DB. */
export function readSessionUsage(context: HostContext, sessionID: string): SessionUsage | undefined {
  try {
    const messages = context.data.session.message.list(sessionID) ?? []
    let last: any
    for (let index = messages.length - 1; index >= 0; index -= 1) {
      const message = messages[index]
      if (message?.type === "assistant" && number(message?.tokens?.output) + number(message?.tokens?.reasoning) > 0) {
        last = message
        break
      }
    }
    if (!last) return undefined
    const tokens = number(last?.tokens?.input) + number(last?.tokens?.output) + number(last?.tokens?.reasoning)
      + number(last?.tokens?.cache?.read) + number(last?.tokens?.cache?.write)
    const providerID = last?.model?.providerID
    const modelID = last?.model?.id
    let limit = 0
    try {
      const session = context.data.session.get(sessionID)
      const location = session?.location ?? context.location ?? context.data.location.default?.()
      const models = context.data.location.model.list(location) ?? []
      const model = models.find((item: any) => item?.providerID === providerID && (item?.id === modelID || item?.modelID === modelID))
      limit = number(model?.limit?.context)
    } catch {
      // Context limit is optional; token usage is still useful without it.
    }
    let cost = 0
    try {
      const session = context.data.session.get(sessionID)
      cost = number(session?.cost)
      if (cost <= 0) {
        cost = messages
          .filter((message: any) => message?.type === "assistant")
          .reduce((sum: number, message: any) => sum + number(message?.cost), 0)
      }
    } catch {
      // Cost is optional.
    }
    return { tokens, limit, percent: limit > 0 ? Math.round((tokens / limit) * 100) : 0, cost }
  } catch {
    return undefined
  }
}
