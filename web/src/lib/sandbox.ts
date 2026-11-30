import type { CommandRequest, Step } from './types'

/** The server's cap on commands in a "last" replay (server/runner.py). */
export const MAX_HISTORY = 5_000

/** Everything up to and including the current step: what a new order replays on top of. */
export function baseCommands(steps: Step[], index: number): CommandRequest[] {
  return steps.slice(0, index + 1).map((s) => s.command)
}

/**
 * Add `item` after the current step, dropping anything later. Scrubbing back and
 * submitting therefore starts a new timeline from that step. The new item is at
 * index `result.length - 1`.
 */
export function branch<T>(items: T[], index: number, item: T): T[] {
  return [...items.slice(0, index + 1), item]
}

/** Whether the replay plus one more order still fits under the server cap. */
export function hasRoom(steps: Step[], index: number): boolean {
  return Math.min(index + 1, steps.length) + 1 <= MAX_HISTORY
}
