import { describe, expect, it } from 'vitest'
import { baseCommands, branch, hasRoom, MAX_HISTORY } from './sandbox'
import type { Step } from './types'

const step = (index: number): Step => ({
  index,
  command: { type: 'cancel', order_id: index },
  events: [],
  snapshot: { bids: [], asks: [], hidden_levels: { bids: 0, asks: 0 } },
})

describe('branch', () => {
  it('appends at the end when you are at the latest step', () => {
    expect(branch(['a', 'b', 'c'], 2, 'd')).toEqual(['a', 'b', 'c', 'd'])
  })
  it('drops everything after the current step when you are scrubbed back', () => {
    expect(branch(['a', 'b', 'c', 'd'], 1, 'x')).toEqual(['a', 'b', 'x'])
  })
  it('starts a history from nothing', () => {
    expect(branch([], 0, 'a')).toEqual(['a'])
  })
  it('does not mutate its input', () => {
    const items = ['a', 'b', 'c']
    branch(items, 0, 'x')
    expect(items).toEqual(['a', 'b', 'c'])
  })
})

describe('baseCommands', () => {
  const steps = [step(0), step(1), step(2)]
  it('is every command up to and including the current step', () => {
    expect(baseCommands(steps, 1).map((c) => (c as { order_id: number }).order_id)).toEqual([0, 1])
  })
  it('is empty when there is no history yet', () => {
    expect(baseCommands([], 0)).toEqual([])
  })
})

describe('hasRoom', () => {
  it('is true while the replay plus one new order fits the server cap', () => {
    const steps = Array.from({ length: MAX_HISTORY - 1 }, (_, i) => step(i))
    expect(hasRoom(steps, steps.length - 1)).toBe(true)
  })
  it('is false once the history is full', () => {
    const steps = Array.from({ length: MAX_HISTORY }, (_, i) => step(i))
    expect(hasRoom(steps, steps.length - 1)).toBe(false)
  })
  it('is true again after scrubbing back, because branching drops the tail', () => {
    const steps = Array.from({ length: MAX_HISTORY }, (_, i) => step(i))
    expect(hasRoom(steps, 10)).toBe(true)
  })
})
