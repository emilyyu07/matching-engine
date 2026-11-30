import type { CommandRequest } from './types'

/** The server replays at most this many commands in one "all" request. */
export const MAX_SHARED = 300

/**
 * What a link restores. `kept` is how many leading steps are still the
 * scenario's own; `extra` are the orders placed after that. A plain scenario
 * step has no extra orders, so `kept` is null.
 */
export type Share = {
  scenario: string
  index: number
  kept: number | null
  extra: CommandRequest[]
}

export function canShare(kept: number, extra: CommandRequest[]): boolean {
  return kept + extra.length <= MAX_SHARED
}

function toBase64Url(text: string): string {
  let binary = ''
  for (const byte of new TextEncoder().encode(text)) binary += String.fromCharCode(byte)
  return btoa(binary).replaceAll('+', '-').replaceAll('/', '_').replace(/=+$/, '')
}

function fromBase64Url(text: string): string {
  const padded = text.replaceAll('-', '+').replaceAll('_', '/') + '='.repeat((4 - (text.length % 4)) % 4)
  const binary = atob(padded)
  return new TextDecoder('utf-8', { fatal: true }).decode(Uint8Array.from(binary, (c) => c.charCodeAt(0)))
}

/** The part after `#`. Human-readable for a plain scenario step. */
export function encodeShare(share: Share): string {
  const params = new URLSearchParams({ s: share.scenario, i: String(share.index) })
  if (share.extra.length > 0) {
    params.set('k', String(share.kept ?? 0))
    params.set('a', toBase64Url(JSON.stringify(share.extra)))
  }
  return params.toString()
}

const SLUG = /^[a-z0-9-]+$/
const whole = (text: string | null): number | null =>
  text !== null && /^\d+$/.test(text) ? Number(text) : null

/**
 * Parse a link's fragment. A link is untrusted input, so anything unexpected gives
 * null (the server still validates every command on its own).
 */
export function decodeShare(hash: string): Share | null {
  const params = new URLSearchParams(hash.replace(/^#/, ''))
  const scenario = params.get('s')
  const index = whole(params.get('i'))
  if (scenario === null || !SLUG.test(scenario) || index === null) return null

  const encoded = params.get('a')
  if (encoded === null) return { scenario, index, kept: null, extra: [] }

  const kept = whole(params.get('k'))
  if (kept === null) return null
  let extra: unknown
  try {
    extra = JSON.parse(fromBase64Url(encoded))
  } catch {
    return null
  }
  if (!Array.isArray(extra)) return null
  const shaped = extra.every(
    (c) => typeof c === 'object' && c !== null && !Array.isArray(c) && typeof c.type === 'string',
  )
  if (!shaped || !canShare(kept, extra)) return null
  return { scenario, index, kept, extra: extra as CommandRequest[] }
}
