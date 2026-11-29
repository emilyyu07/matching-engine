import { describe, expect, it } from 'vitest'
import {
  askSlots,
  barFraction,
  bidSlots,
  describeEvent,
  lastTradePrice,
  maxCumulative,
  outcomeOf,
  overflow,
  maxLevelExtent,
  segmentWidths,
  spread,
  withCumulative,
} from './ladder'
import type { BookEvent, LevelView, OrderView, Snapshot, Step } from './types'

const level = (price: number, total: number): LevelView => ({
  price,
  total,
  orders: [],
  hidden_orders: 0,
})
const book = (bids: LevelView[], asks: LevelView[]): Snapshot => ({
  bids,
  asks,
  hidden_levels: { bids: 0, asks: 0 },
})
const order = (id: number, remaining: number): OrderView => ({
  id,
  remaining,
  qty: remaining,
  stp_id: null,
})
const trade: BookEvent = {
  type: 'trade',
  seq: 3,
  price: 100,
  qty: 5,
  resting_order_id: 1,
  incoming_order_id: 3,
  aggressor_side: 'buy',
}
const rested: BookEvent = {
  type: 'rested',
  seq: 1,
  order_id: 1,
  side: 'sell',
  price: 100,
  remaining: 5,
}
const cancelled: BookEvent = {
  type: 'cancelled',
  seq: 2,
  order_id: 2,
  remaining: 3,
  purpose: 'self_trade_prevented',
}
const rejected: BookEvent = { type: 'rejected', seq: 4, reason: 'price_not_positive' }
const step = (index: number, events: BookEvent[]): Step => ({
  index,
  command: { type: 'cancel', order_id: 1 },
  events,
  snapshot: book([], []),
})

const partial = (id: number, remaining: number, qty: number): OrderView => ({
  id,
  remaining,
  qty,
  stp_id: null,
})
const withOrders = (price: number, orders: OrderView[]): LevelView => ({
  price,
  total: orders.reduce((sum, o) => sum + o.remaining, 0),
  orders,
  hidden_orders: 0,
})

describe('withCumulative', () => {
  it('runs a total outward from the best level', () => {
    const rows = withCumulative([level(101, 5), level(102, 4), level(103, 6)])
    expect(rows.map((r) => r.cumulative)).toEqual([5, 9, 15])
    expect(rows.map((r) => r.level.price)).toEqual([101, 102, 103])
  })
  it('is empty for no levels', () => {
    expect(withCumulative([])).toEqual([])
  })
})

describe('maxCumulative', () => {
  it('is the deeper side, so both sides share one bar scale', () => {
    const snap = book([level(99, 4), level(98, 5)], [level(101, 3)])
    expect(maxCumulative(snap)).toBe(9)
  })
  it('is 0 for an empty book', () => {
    expect(maxCumulative(book([], []))).toBe(0)
  })
})

describe('barFraction', () => {
  it('scales to the maximum', () => {
    expect(barFraction(3, 12)).toBe(0.25)
  })
  it('is 0 rather than NaN when nothing rests', () => {
    expect(barFraction(0, 0)).toBe(0)
  })
})

describe('spread', () => {
  it('is best ask minus best bid', () => {
    expect(spread(book([level(99, 1)], [level(101, 1)]))).toBe(2)
  })
  it('is null unless both sides have a level', () => {
    expect(spread(book([level(99, 1)], []))).toBeNull()
    expect(spread(book([], [level(101, 1)]))).toBeNull()
  })
})

describe('askSlots', () => {
  it('shows the best ask last, nearest the touch, padding blanks on top', () => {
    expect(askSlots(['a', 'b', 'c'], 4)).toEqual([null, 'c', 'b', 'a'])
  })
  it('keeps only the best n when there are more levels than slots', () => {
    expect(askSlots(['a', 'b', 'c'], 2)).toEqual(['b', 'a'])
  })
  it('is all blanks for an empty side', () => {
    expect(askSlots([], 3)).toEqual([null, null, null])
  })
})

describe('bidSlots', () => {
  it('shows the best bid first, nearest the touch, padding blanks below', () => {
    expect(bidSlots(['a', 'b'], 4)).toEqual(['a', 'b', null, null])
  })
  it('keeps only the best n when there are more levels than slots', () => {
    expect(bidSlots(['a', 'b', 'c'], 2)).toEqual(['a', 'b'])
  })
})

describe('overflow', () => {
  it('counts levels past the slots plus those the server already dropped', () => {
    expect(overflow(6, 3, 4)).toBe(5)
  })
  it('is 0 when everything fits', () => {
    expect(overflow(3, 0, 4)).toBe(0)
  })
})

describe('scales cover only the levels actually drawn', () => {
  const deep = book(
    [],
    [withOrders(101, [partial(1, 2, 2)]), withOrders(102, [partial(2, 9, 9)])],
  )
  it('maxCumulative ignores levels beyond the limit', () => {
    expect(maxCumulative(deep)).toBe(11)
    expect(maxCumulative(deep, 1)).toBe(2)
  })
  it('maxLevelExtent ignores levels beyond the limit', () => {
    expect(maxLevelExtent(deep)).toBe(9)
    expect(maxLevelExtent(deep, 1)).toBe(2)
  })
})

describe('maxLevelExtent', () => {
  it('counts what orders were, not what is left, so a ghost still fits', () => {
    const snap = book([], [withOrders(100, [partial(1, 3, 5), partial(2, 3, 3)])])
    expect(maxLevelExtent(snap)).toBe(8)
  })
  it('is the biggest level on either side', () => {
    const snap = book(
      [withOrders(99, [partial(3, 2, 2)])],
      [withOrders(101, [partial(1, 4, 4), partial(2, 1, 1)])],
    )
    expect(maxLevelExtent(snap)).toBe(5)
  })
  it('is 0 for an empty book', () => {
    expect(maxLevelExtent(book([], []))).toBe(0)
  })
})

describe('segmentWidths', () => {
  it('slot is the original size on the shared scale; filled is the share left', () => {
    expect(segmentWidths([partial(1, 3, 5), partial(2, 3, 3)], 10)).toEqual([
      { slot: 0.5, filled: 0.6 },
      { slot: 0.3, filled: 1 },
    ])
  })
  it('an untouched order has no ghost: filled is exactly 1', () => {
    expect(segmentWidths([partial(1, 4, 4)], 8)).toEqual([{ slot: 0.5, filled: 1 }])
  })
  it('is empty for an empty queue, and never NaN when the scale is 0', () => {
    expect(segmentWidths([], 8)).toEqual([])
    expect(segmentWidths([partial(1, 3, 3)], 0)).toEqual([{ slot: 0, filled: 1 }])
  })
})

describe('outcomeOf', () => {
  it('a reject outranks everything else in the step', () => {
    expect(outcomeOf([trade, rejected])).toBe('rejected')
  })
  it('a trade outranks a cancel and a rest', () => {
    expect(outcomeOf([cancelled, trade, rested])).toBe('trade')
  })
  it('a cancel outranks a rest', () => {
    expect(outcomeOf([rested, cancelled])).toBe('cancelled')
  })
  it('a lone rest is a rest', () => {
    expect(outcomeOf([rested])).toBe('rested')
  })
})

describe('lastTradePrice', () => {
  const steps = [step(0, [rested]), step(1, [trade]), step(2, [cancelled])]
  it('is null before any trade', () => {
    expect(lastTradePrice(steps, 0)).toBeNull()
  })
  it('looks back from the current step', () => {
    expect(lastTradePrice(steps, 2)).toBe(100)
  })
  it('does not look ahead of the current step', () => {
    expect(lastTradePrice(steps, 0)).toBeNull()
  })
  it('uses the latest trade within a step', () => {
    const later = { ...trade, price: 102 }
    expect(lastTradePrice([step(0, [trade, later])], 0)).toBe(102)
  })
})

describe('describeEvent', () => {
  it('trade: quantity, price, and who traded with whom', () => {
    expect(describeEvent(trade)).toEqual({ label: 'Trade', text: '5 @ 100 · #1 ← #3' })
  })
  it('rested', () => {
    expect(describeEvent(rested)).toEqual({ label: 'Rested', text: '#1 sell 5 @ 100' })
  })
  it('cancelled names the purpose in words', () => {
    expect(describeEvent(cancelled)).toEqual({
      label: 'Cancelled',
      text: '#2 · 3 left · self-trade prevented',
    })
  })
  it('rejected shows the reason in words', () => {
    expect(describeEvent(rejected)).toEqual({ label: 'Rejected', text: 'price not positive' })
  })
})
