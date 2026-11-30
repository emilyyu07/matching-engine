import type { CommandRequest } from './types'

/**
 * Orders the engine must reject. The form can't make these (it only sends
 * numbers you typed), so they are canned: each one shows a different reject
 * reason, and still uses up a sequence number.
 */
export const INVALID_ORDERS: { label: string; command: CommandRequest }[] = [
  { label: 'Price 0', command: { type: 'limit', side: 'buy', price: 0, qty: 1 } },
  { label: 'Quantity 1.5', command: { type: 'limit', side: 'buy', price: 100, qty: 1.5 } },
  { label: 'Quantity true', command: { type: 'limit', side: 'buy', price: 100, qty: true } },
  { label: 'Side “hold”', command: { type: 'limit', side: 'hold', price: 100, qty: 1 } },
  {
    label: 'Self-trade prevention group without a policy',
    command: { type: 'limit', side: 'buy', price: 100, qty: 1, stp_id: 1 },
  },
  { label: 'Cancel an order that isn’t resting', command: { type: 'cancel', order_id: 9999 } },
]
