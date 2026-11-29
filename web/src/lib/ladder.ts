import type { BookEvent, LevelView, OrderView, Snapshot, Step } from './types'

export type Row = { level: LevelView; cumulative: number }
export type Outcome = 'trade' | 'rested' | 'cancelled' | 'rejected'

/** Levels best-first, each with the running total from the touch outward. */
export function withCumulative(levels: LevelView[]): Row[] {
  let running = 0
  return levels.map((level) => {
    running += level.total
    return { level, cumulative: running }
  })
}

/** The deeper side's cumulative total over the first `limit` levels (the ones drawn). */
export function maxCumulative(snapshot: Snapshot, limit = Infinity): number {
  const depth = (levels: LevelView[]) =>
    levels.slice(0, limit).reduce((sum, l) => sum + l.total, 0)
  return Math.max(depth(snapshot.bids), depth(snapshot.asks))
}

export function barFraction(value: number, max: number): number {
  return max > 0 ? value / max : 0
}

/** Best ask minus best bid; null when either side is empty. */
export function spread(snapshot: Snapshot): number | null {
  const bid = snapshot.bids[0]?.price
  const ask = snapshot.asks[0]?.price
  return bid === undefined || ask === undefined ? null : ask - bid
}

/** Levels drawn per side. Fixed, so the touch never moves as the book changes. */
export const SLOTS = 4

/** Asks best-first in, exactly `n` rows out: best nearest the touch, blanks on top. */
export function askSlots<T>(rows: T[], n: number): (T | null)[] {
  const shown = rows.slice(0, n).reverse()
  return [...Array<null>(n - shown.length).fill(null), ...shown]
}

/** Bids best-first in, exactly `n` rows out: best nearest the touch, blanks below. */
export function bidSlots<T>(rows: T[], n: number): (T | null)[] {
  const shown = rows.slice(0, n)
  return [...shown, ...Array<null>(n - shown.length).fill(null)]
}

/** Levels not drawn: past the slots, plus those the server already dropped. */
export function overflow(count: number, hidden: number, n: number): number {
  return Math.max(0, count - n) + hidden
}

/** The widest drawn level by original order sizes: the scale shared by every queue strip. */
export function maxLevelExtent(snapshot: Snapshot, limit = Infinity): number {
  const extent = (level: LevelView) => level.orders.reduce((sum, o) => sum + o.qty, 0)
  return Math.max(
    0,
    ...snapshot.bids.slice(0, limit).map(extent),
    ...snapshot.asks.slice(0, limit).map(extent),
  )
}

/**
 * Per order: `slot` is its original size as a fraction of `max`; `filled` is the
 * share of that slot still resting (1 when untouched, so no ghost is drawn).
 */
export function segmentWidths(
  orders: OrderView[],
  max: number,
): { slot: number; filled: number }[] {
  return orders.map((o) => ({
    slot: barFraction(o.qty, max),
    filled: o.qty > 0 ? o.remaining / o.qty : 1,
  }))
}

/** What a step did, for colouring: reject > trade > cancel > rest. */
export function outcomeOf(events: BookEvent[]): Outcome {
  const has = (type: BookEvent['type']) => events.some((e) => e.type === type)
  if (has('rejected')) return 'rejected'
  if (has('trade')) return 'trade'
  if (has('cancelled')) return 'cancelled'
  return 'rested'
}

/** Price of the most recent trade at or before `upTo`, or null. */
export function lastTradePrice(steps: Step[], upTo: number): number | null {
  for (let i = Math.min(upTo, steps.length - 1); i >= 0; i--) {
    const trades = steps[i].events.filter((e) => e.type === 'trade')
    const last = trades[trades.length - 1]
    if (last) return last.price
  }
  return null
}

const PURPOSE: Record<string, string> = {
  requested: 'requested',
  unfilled: 'unfilled',
  self_trade_prevented: 'self-trade prevented',
}

export function describeEvent(event: BookEvent): { label: string; text: string } {
  switch (event.type) {
    case 'trade':
      return {
        label: 'Trade',
        text: `${event.qty} @ ${event.price} · #${event.resting_order_id} ← #${event.incoming_order_id}`,
      }
    case 'rested':
      return {
        label: 'Rested',
        text: `#${event.order_id} ${event.side} ${event.remaining} @ ${event.price}`,
      }
    case 'cancelled':
      return {
        label: 'Cancelled',
        text: `#${event.order_id} · ${event.remaining} left · ${PURPOSE[event.purpose] ?? event.purpose}`,
      }
    case 'rejected':
      return { label: 'Rejected', text: event.reason.replaceAll('_', ' ') }
  }
}
