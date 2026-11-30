import { lastTradePrice } from './ladder'
import type { Side, Step } from './types'

export type Stats = {
  seq: number
  mid: number | null
  spread: number | null
  last: number | null
  volume: number
  trades: number
}

export type TapeRow = {
  seq: number
  price: number
  qty: number
  aggressor: Side
  resting: number
  incoming: number
}

/**
 * Figures for the status strip at step `index`. There is no clock in this engine:
 * priority is by sequence number, and every command (even a reject) uses one,
 * so the step number is the sequence number.
 */
export function marketStats(steps: Step[], index: number): Stats {
  const current = steps[index]
  let volume = 0
  let trades = 0
  for (const step of steps.slice(0, index + 1)) {
    for (const event of step.events) {
      if (event.type === 'trade') {
        volume += event.qty
        trades += 1
      }
    }
  }
  const bid = current?.snapshot.bids[0]?.price
  const ask = current?.snapshot.asks[0]?.price
  const touching = bid !== undefined && ask !== undefined
  return {
    seq: current ? index + 1 : 0,
    mid: touching ? (bid + ask) / 2 : null,
    spread: touching ? ask - bid : null,
    last: lastTradePrice(steps, index),
    volume,
    trades,
  }
}

export function formatMid(mid: number): string {
  return Number.isInteger(mid) ? String(mid) : mid.toFixed(1)
}

/** Trades up to step `index`, newest first, at most `limit` of them. */
export function tapeRows(steps: Step[], index: number, limit = 40): TapeRow[] {
  const rows: TapeRow[] = []
  steps.slice(0, index + 1).forEach((step, i) => {
    for (const event of step.events) {
      if (event.type === 'trade') {
        rows.push({
          seq: i + 1,
          price: event.price,
          qty: event.qty,
          aggressor: event.aggressor_side,
          resting: event.resting_order_id,
          incoming: event.incoming_order_id,
        })
      }
    }
  })
  return rows.reverse().slice(0, limit)
}
