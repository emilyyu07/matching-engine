import { describe, expect, it } from 'vitest'
import { narrate } from './narrate'
import type { BookEvent, CommandRequest } from './types'

const trade = (price: number, qty: number, resting: number, incoming: number): BookEvent => ({
  type: 'trade',
  seq: incoming,
  price,
  qty,
  resting_order_id: resting,
  incoming_order_id: incoming,
  aggressor_side: 'buy',
})
const rested = (id: number, price: number, remaining: number): BookEvent => ({
  type: 'rested',
  seq: id,
  order_id: id,
  side: 'buy',
  price,
  remaining,
})

describe('narrate', () => {
  it('a limit order that trades and then rests', () => {
    const cmd: CommandRequest = { type: 'limit', side: 'buy', price: 101, qty: 8 }
    expect(narrate(cmd, [trade(100, 5, 1, 3), rested(3, 101, 3)])).toBe(
      'Buy 8 @ 101. Traded 5 @ 100. Rested 3 @ 101.',
    )
  })

  it('a sweep reports the price range and the number of fills', () => {
    const cmd: CommandRequest = { type: 'market', side: 'buy', qty: 6 }
    const events = [trade(100, 2, 1, 4), trade(101, 3, 2, 4), trade(102, 1, 3, 4)]
    expect(narrate(cmd, events)).toBe('Market buy 6. Traded 6 between 100 and 102 in 3 fills.')
  })

  it('a market remainder is cancelled, not rested', () => {
    const cmd: CommandRequest = { type: 'market', side: 'buy', qty: 5 }
    const cancelled: BookEvent = {
      type: 'cancelled',
      seq: 2,
      order_id: 2,
      remaining: 3,
      purpose: 'unfilled',
    }
    expect(narrate(cmd, [trade(100, 2, 1, 2), cancelled])).toBe(
      'Market buy 5. Traded 2 @ 100. Cancelled the unfilled 3.',
    )
  })

  it('a requested cancel is one sentence, not a restatement', () => {
    const cancelled: BookEvent = {
      type: 'cancelled',
      seq: 4,
      order_id: 2,
      remaining: 2,
      purpose: 'requested',
    }
    expect(narrate({ type: 'cancel', order_id: 2 }, [cancelled])).toBe(
      'Cancelled order #2 (2 left).',
    )
  })

  it('a reject names its reason in words', () => {
    const cmd: CommandRequest = { type: 'limit', side: 'buy', price: 0, qty: 1 }
    const rejected: BookEvent = { type: 'rejected', seq: 1, reason: 'price_not_positive' }
    expect(narrate(cmd, [rejected])).toBe('Buy 1 @ 0. Rejected: price not positive.')
  })

  it('shows a wrong side literally instead of hiding it', () => {
    const cmd: CommandRequest = { type: 'limit', side: 'hold', price: 100, qty: 1 }
    const rejected: BookEvent = { type: 'rejected', seq: 1, reason: 'side_invalid' }
    expect(narrate(cmd, [rejected])).toBe('Side "hold" 1 @ 100. Rejected: side invalid.')
  })

  it('a cancel of an order that is not resting is a reject', () => {
    const rejected: BookEvent = { type: 'rejected', seq: 9, reason: 'order_not_resting' }
    expect(narrate({ type: 'cancel', order_id: 99 }, [rejected])).toBe(
      'Cancel order #99. Rejected: order not resting.',
    )
  })

  it('self-trade prevention in event order, with the group named', () => {
    const cmd: CommandRequest = {
      type: 'limit',
      side: 'buy',
      price: 101,
      qty: 3,
      stp_id: 1,
      stp_policy: 'cancel_oldest',
    }
    const stp: BookEvent = {
      type: 'cancelled',
      seq: 3,
      order_id: 1,
      remaining: 5,
      purpose: 'self_trade_prevented',
    }
    expect(narrate(cmd, [stp, trade(101, 2, 2, 3), rested(3, 101, 1)])).toBe(
      'Buy 3 @ 101 (self-trade prevention group 1). Self-trade prevention cancelled order #1 (5 left). Traded 2 @ 101. Rested 1 @ 101.',
    )
  })
})
