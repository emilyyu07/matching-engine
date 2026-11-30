import { describe, expect, it } from 'vitest'
import { toCommand, type OrderForm } from './order'

const form = (over: Partial<OrderForm> = {}): OrderForm => ({
  side: 'buy',
  kind: 'limit',
  price: '100',
  qty: '5',
  stpOn: false,
  stpId: '',
  policy: 'cancel_newest',
  ...over,
})

describe('toCommand', () => {
  it('builds a limit order', () => {
    expect(toCommand(form())).toEqual({
      command: { type: 'limit', side: 'buy', price: 100, qty: 5 },
    })
  })
  it('builds a market order and ignores the price field', () => {
    expect(toCommand(form({ kind: 'market', side: 'sell', price: 'junk' }))).toEqual({
      command: { type: 'market', side: 'sell', qty: 5 },
    })
  })
  it('includes the self-trade group only when switched on', () => {
    expect(toCommand(form({ stpOn: true, stpId: '7', policy: 'cancel_oldest' }))).toEqual({
      command: {
        type: 'limit',
        side: 'buy',
        price: 100,
        qty: 5,
        stp_id: 7,
        stp_policy: 'cancel_oldest',
      },
    })
    expect(toCommand(form({ stpOn: false, stpId: '7' }))).toEqual({
      command: { type: 'limit', side: 'buy', price: 100, qty: 5 },
    })
  })

  it('lets wrong *values* through for the engine to reject', () => {
    expect(toCommand(form({ price: '0' }))).toMatchObject({ command: { price: 0 } })
    expect(toCommand(form({ qty: '-3' }))).toMatchObject({ command: { qty: -3 } })
    expect(toCommand(form({ qty: '1.5' }))).toMatchObject({ command: { qty: 1.5 } })
  })

  it('refuses only what cannot be sent at all', () => {
    expect(toCommand(form({ price: '' }))).toEqual({ error: 'Enter a price' })
    expect(toCommand(form({ qty: ' ' }))).toEqual({ error: 'Enter a quantity' })
    expect(toCommand(form({ qty: 'abc' }))).toEqual({ error: 'Enter a quantity' })
    expect(toCommand(form({ price: String(2 ** 53) }))).toEqual({ error: 'Price is too large' })
    expect(toCommand(form({ stpOn: true, stpId: '' }))).toEqual({ error: 'Enter a group number' })
  })

  it('does not ask for a price on a market order', () => {
    expect(toCommand(form({ kind: 'market', price: '' }))).toHaveProperty('command')
  })
})
