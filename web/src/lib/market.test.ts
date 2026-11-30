import { describe, expect, it } from 'vitest'
import { formatMid, marketStats, tapeRows } from './market'
import type { BookEvent, LevelView, Snapshot, Step } from './types'

const level = (price: number): LevelView => ({ price, total: 1, orders: [], hidden_orders: 0 })
const snap = (bid?: number, ask?: number): Snapshot => ({
  bids: bid === undefined ? [] : [level(bid)],
  asks: ask === undefined ? [] : [level(ask)],
  hidden_levels: { bids: 0, asks: 0 },
})
const trade = (price: number, qty: number, aggressor: 'buy' | 'sell' = 'buy'): BookEvent => ({
  type: 'trade',
  seq: 0,
  price,
  qty,
  resting_order_id: 1,
  incoming_order_id: 2,
  aggressor_side: aggressor,
})
const step = (index: number, events: BookEvent[], snapshot = snap()): Step => ({
  index,
  command: { type: 'cancel', order_id: 1 },
  events,
  snapshot,
})

// step 0: rest, step 1: buy trades 5 @ 100, step 2: sell trades 3 @ 99, step 3: rest
const steps = [
  step(0, [], snap(undefined, 100)),
  step(1, [trade(100, 5, 'buy')], snap(99, 101)),
  step(2, [trade(99, 3, 'sell'), trade(98, 1, 'sell')], snap(97, 100)),
  step(3, [], snap(99, 102)),
]

describe('marketStats', () => {
  it('seq is the command number: the engine uses one per command', () => {
    expect(marketStats(steps, 0).seq).toBe(1)
    expect(marketStats(steps, 3).seq).toBe(4)
  })
  it('is all zeros and nulls before any history', () => {
    expect(marketStats([], 0)).toEqual({
      seq: 0,
      mid: null,
      spread: null,
      last: null,
      volume: 0,
      trades: 0,
    })
  })
  it('counts volume and trades up to the current step only', () => {
    expect(marketStats(steps, 1)).toMatchObject({ volume: 5, trades: 1 })
    expect(marketStats(steps, 3)).toMatchObject({ volume: 9, trades: 3 })
  })
  it('last is the most recent trade price at or before the step', () => {
    expect(marketStats(steps, 0).last).toBeNull()
    expect(marketStats(steps, 3).last).toBe(98)
  })
  it('mid and spread come from the touch, and are null when one side is empty', () => {
    expect(marketStats(steps, 3)).toMatchObject({ mid: 100.5, spread: 3 })
    expect(marketStats(steps, 0)).toMatchObject({ mid: null, spread: null })
  })
})

describe('formatMid', () => {
  it('shows whole numbers plainly and halves with one decimal', () => {
    expect(formatMid(100)).toBe('100')
    expect(formatMid(100.5)).toBe('100.5')
  })
})

describe('tapeRows', () => {
  it('lists trades newest first, with the step they happened in', () => {
    const rows = tapeRows(steps, 3)
    expect(rows.map((r) => [r.seq, r.price, r.qty])).toEqual([
      [3, 98, 1],
      [3, 99, 3],
      [2, 100, 5],
    ])
  })
  it('records which side was the aggressor', () => {
    expect(tapeRows(steps, 3).map((r) => r.aggressor)).toEqual(['sell', 'sell', 'buy'])
  })
  it('does not show trades from steps you have not reached', () => {
    expect(tapeRows(steps, 1).map((r) => r.price)).toEqual([100])
    expect(tapeRows(steps, 0)).toEqual([])
  })
  it('keeps only the newest `limit` rows', () => {
    expect(tapeRows(steps, 3, 2).map((r) => r.price)).toEqual([98, 99])
  })
})
