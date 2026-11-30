import { describe, expect, it } from 'vitest'
import { findOrder } from './inspect'
import type { LevelView, OrderView, Snapshot } from './types'

const order = (id: number, remaining: number, qty = remaining, stp: number | null = null): OrderView => ({
  id,
  remaining,
  qty,
  stp_id: stp,
})
const level = (price: number, orders: OrderView[], hidden = 0): LevelView => ({
  price,
  total: orders.reduce((s, o) => s + o.remaining, 0),
  orders,
  hidden_orders: hidden,
})
const snap = (bids: LevelView[], asks: LevelView[]): Snapshot => ({
  bids,
  asks,
  hidden_levels: { bids: 0, asks: 0 },
})

const book = snap(
  [level(99, [order(5, 4), order(6, 2)]), level(98, [order(7, 5)])],
  [level(101, [order(1, 3, 5), order(2, 3), order(8, 1, 1, 7)], 2)],
)

describe('findOrder', () => {
  it('finds a bid and reports its side and price', () => {
    expect(findOrder(book, 7)).toMatchObject({ side: 'buy', price: 98, position: 1 })
  })
  it('finds an ask', () => {
    expect(findOrder(book, 1)).toMatchObject({ side: 'sell', price: 101 })
  })
  it('returns the order itself, with how much of it has been filled', () => {
    const found = findOrder(book, 1)
    expect(found?.order).toEqual(order(1, 3, 5))
  })
  it('position is 1-based within its price level, front first', () => {
    expect(findOrder(book, 5)?.position).toBe(1)
    expect(findOrder(book, 6)?.position).toBe(2)
    expect(findOrder(book, 8)?.position).toBe(3)
  })
  it('counts the orders the server did not send in the queue length', () => {
    expect(findOrder(book, 2)?.of).toBe(5) // 3 shown + 2 hidden
  })
  it('says how much must trade before it: the lots and orders ahead of it', () => {
    expect(findOrder(book, 5)).toMatchObject({ aheadQty: 0, aheadOrders: 0 })
    expect(findOrder(book, 6)).toMatchObject({ aheadQty: 4, aheadOrders: 1 })
    expect(findOrder(book, 8)).toMatchObject({ aheadQty: 6, aheadOrders: 2 })
  })
  it('is null for an order that is not resting', () => {
    expect(findOrder(book, 99)).toBeNull()
  })
  it('is null on an empty book', () => {
    expect(findOrder(snap([], []), 1)).toBeNull()
  })
})
