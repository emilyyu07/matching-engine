import type { BookEvent, CommandRequest, TradeEvent } from './types'

// Request values may be wrong on purpose, so show them literally.
const show = (v: unknown): string => (typeof v === 'number' ? String(v) : JSON.stringify(v))
const sideWord = (side: unknown): string =>
  side === 'buy' ? 'Buy' : side === 'sell' ? 'Sell' : `Side ${show(side)}`

function describeCommand(command: CommandRequest): string {
  if (command.type === 'cancel') return `Cancel order #${show(command.order_id)}`
  const group = command.stp_id !== undefined ? ` (self-trade prevention group ${show(command.stp_id)})` : ''
  if (command.type === 'market') {
    const side = command.side === 'buy' || command.side === 'sell' ? command.side : sideWord(command.side)
    return `Market ${side} ${show(command.qty)}${group}`
  }
  return `${sideWord(command.side)} ${show(command.qty)} @ ${show(command.price)}${group}`
}

function describeTrades(trades: TradeEvent[]): string {
  const total = trades.reduce((sum, t) => sum + t.qty, 0)
  const prices = trades.map((t) => t.price)
  const [low, high] = [Math.min(...prices), Math.max(...prices)]
  const where = low === high ? `@ ${low}` : `between ${low} and ${high}`
  const fills = trades.length > 1 ? ` in ${trades.length} fills` : ''
  return `Traded ${total} ${where}${fills}.`
}

/** A plain-English sentence or two for a step the user made (scenarios have written captions). */
export function narrate(command: CommandRequest, events: BookEvent[]): string {
  const first = events[0]
  if (command.type === 'cancel' && first?.type === 'cancelled' && first.purpose === 'requested') {
    return `Cancelled order #${first.order_id} (${first.remaining} left).`
  }

  const trades = events.filter((e): e is TradeEvent => e.type === 'trade')
  const parts: string[] = []
  let tradesDone = false
  for (const event of events) {
    switch (event.type) {
      case 'trade':
        if (!tradesDone) parts.push(describeTrades(trades))
        tradesDone = true
        break
      case 'rested':
        parts.push(`Rested ${event.remaining} @ ${event.price}.`)
        break
      case 'cancelled':
        parts.push(
          event.purpose === 'unfilled'
            ? `Cancelled the unfilled ${event.remaining}.`
            : event.purpose === 'self_trade_prevented'
              ? `Self-trade prevention cancelled order #${event.order_id} (${event.remaining} left).`
              : `Cancelled order #${event.order_id} (${event.remaining} left).`,
        )
        break
      case 'rejected':
        parts.push(`Rejected: ${event.reason.replaceAll('_', ' ')}.`)
        break
    }
  }
  return [`${describeCommand(command)}.`, ...parts].join(' ')
}
