import { describe, expect, it } from 'vitest'
import { canShare, decodeShare, encodeShare, MAX_SHARED, type Share } from './share'
import type { CommandRequest } from './types'

// Unpadded base64url, the same alphabet the real links use.
const b64u = (text: string) =>
  btoa(text).replaceAll('+', '-').replaceAll('/', '_').replace(/=+$/, '')

const limit = (price: number): CommandRequest => ({ type: 'limit', side: 'buy', price, qty: 1 })

describe('encodeShare / decodeShare', () => {
  it('a scenario step is just its name and step', () => {
    const share: Share = { scenario: 'market-sweep', index: 2, kept: null, extra: [] }
    expect(encodeShare(share)).toBe('s=market-sweep&i=2')
    expect(decodeShare('s=market-sweep&i=2')).toEqual(share)
  })

  it('round-trips orders placed after a scenario prefix', () => {
    const share: Share = {
      scenario: 'partial-fill-keeps-spot',
      index: 4,
      kept: 3,
      extra: [limit(99), { type: 'cancel', order_id: 2 }],
    }
    expect(decodeShare(encodeShare(share))).toEqual(share)
  })

  it('accepts the leading # that location.hash has', () => {
    expect(decodeShare('#s=rejects&i=0')).toMatchObject({ scenario: 'rejects', index: 0 })
  })

  it('keeps wrong-on-purpose values exactly as typed', () => {
    const odd: CommandRequest = {
      type: 'limit',
      side: 'hold',
      price: 1.5,
      qty: true,
      stp_id: 1,
      stp_policy: 'nope',
    }
    const share: Share = { scenario: 'rejects', index: 1, kept: 0, extra: [odd] }
    expect(decodeShare(encodeShare(share))?.extra).toEqual([odd])
  })

  it('survives non-ASCII text in a command', () => {
    const odd: CommandRequest = { type: 'limit', side: 'bü🙂', price: 1, qty: 1 }
    const share: Share = { scenario: 'rejects', index: 0, kept: 0, extra: [odd] }
    expect(decodeShare(encodeShare(share))?.extra).toEqual([odd])
  })

  it('the orders part is URL-safe', () => {
    const share: Share = { scenario: 'rejects', index: 0, kept: 0, extra: [limit(1), limit(2)] }
    const a = new URLSearchParams(encodeShare(share)).get('a') ?? ''
    expect(a).toMatch(/^[A-Za-z0-9_-]+$/)
  })
})

describe('decodeShare refuses anything it cannot trust', () => {
  const good = encodeShare({ scenario: 'rejects', index: 0, kept: 0, extra: [limit(1)] })
  const a = new URLSearchParams(good).get('a')

  it.each([
    ['empty', ''],
    ['no scenario', 'i=2'],
    ['path-like scenario', 's=../etc&i=0'],
    ['uppercase scenario', 's=Rejects&i=0'],
    ['no step', 's=rejects'],
    ['non-numeric step', 's=rejects&i=two'],
    ['negative step', 's=rejects&i=-1'],
    ['fractional step', 's=rejects&i=1.5'],
    ['orders without a kept count', `s=rejects&i=0&a=${a}`],
    ['orders that are not base64', 's=rejects&i=0&k=0&a=!!!'],
    ['orders that are not JSON', `s=rejects&i=0&k=0&a=${b64u('nope')}`],
    ['orders that are not a list', `s=rejects&i=0&k=0&a=${b64u('{"type":"limit"}')}`],
    ['an order without a type', `s=rejects&i=0&k=0&a=${b64u('[{"side":"buy"}]')}`],
    ['an order that is not an object', `s=rejects&i=0&k=0&a=${b64u('[1]')}`],
    ['a negative kept count', `s=rejects&i=0&k=-1&a=${a}`],
  ])('%s', (_name, hash) => {
    expect(decodeShare(hash)).toBeNull()
  })

  it('refuses a history longer than the server replays in one go', () => {
    const extra = Array.from({ length: MAX_SHARED + 1 }, (_, i) => limit(i + 1))
    expect(decodeShare(encodeShare({ scenario: 'rejects', index: 0, kept: 0, extra }))).toBeNull()
  })
})

describe('canShare', () => {
  it('allows up to the cap and no more', () => {
    expect(canShare(10, Array(MAX_SHARED - 10).fill(limit(1)))).toBe(true)
    expect(canShare(10, Array(MAX_SHARED - 9).fill(limit(1)))).toBe(false)
  })
})
