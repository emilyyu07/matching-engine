import type { CommandRequest, ReturnMode, Scenario, Step } from './types'

// A non-2xx answer from the server. `index` is the offending command, if any.
export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly index?: number,
  ) {
    super(message)
  }
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init)
  const body = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new ApiError(body.error ?? response.statusText, response.status, body.index)
  }
  return body as T
}

// Stateless replay: the server rebuilds the book from `commands` on every call.
export async function run(commands: CommandRequest[], mode: ReturnMode): Promise<Step[]> {
  const { steps } = await call<{ steps: Step[] }>('/api/run', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ commands, return: mode }),
  })
  return steps
}

export async function getScenarios(): Promise<Scenario[]> {
  const { scenarios } = await call<{ scenarios: Scenario[] }>('/api/scenarios')
  return scenarios
}
