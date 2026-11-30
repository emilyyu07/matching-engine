import type { CommandRequest } from './types'

export type OrderForm = {
  side: 'buy' | 'sell'
  kind: 'limit' | 'market'
  price: string
  qty: string
  stpOn: boolean
  stpId: string
  policy: 'cancel_newest' | 'cancel_oldest'
}

export type Parsed = { command: CommandRequest } | { error: string }

/** JSON numbers beyond this lose precision in JavaScript; the server refuses them too. */
const MAX_SAFE = Number.MAX_SAFE_INTEGER

type Num = { value: number } | { error: 'empty' | 'large' }

function parse(text: string): Num {
  const trimmed = text.trim()
  const value = trimmed === '' ? NaN : Number(trimmed)
  if (!Number.isFinite(value)) return { error: 'empty' }
  if (Math.abs(value) > MAX_SAFE) return { error: 'large' }
  return { value }
}

/**
 * Only checks what cannot be sent at all (blank, not a number, too large to
 * round-trip). Zero, negatives and fractions are sent as typed: whether they
 * are legal is the engine's decision, and its reject is the lesson.
 */
export function toCommand(form: OrderForm): Parsed {
  const number = (text: string, noun: string): { value: number } | { error: string } => {
    const n = parse(text)
    if ('value' in n) return n
    return { error: n.error === 'large' ? `${noun} is too large` : `Enter a ${noun.toLowerCase()}` }
  }

  const qty = number(form.qty, 'Quantity')
  if ('error' in qty) return qty

  let price: { value: number } | undefined
  if (form.kind === 'limit') {
    const p = number(form.price, 'Price')
    if ('error' in p) return p
    price = p
  }

  const stp: { stp_id?: number; stp_policy?: string } = {}
  if (form.stpOn) {
    const id = parse(form.stpId)
    if (!('value' in id)) return { error: 'Enter a group number' }
    stp.stp_id = id.value
    stp.stp_policy = form.policy
  }

  if (form.kind === 'market') {
    return { command: { type: 'market', side: form.side, qty: qty.value, ...stp } }
  }
  return {
    command: { type: 'limit', side: form.side, price: price!.value, qty: qty.value, ...stp },
  }
}
