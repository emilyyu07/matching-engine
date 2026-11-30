import type { OrderView, Side, Snapshot } from './types'

export type Found = {
  order: OrderView
  side: Side
  price: number
  /** 1-based place in its price level's queue, front first. */
  position: number
  /** Orders in that queue, including any the server did not send. */
  of: number
  /** Lots and orders that must trade before this one gets a fill. */
  aheadQty: number
  aheadOrders: number
}

/** Locate a resting order in a snapshot, or null if it is not (or no longer) there. */
export function findOrder(snapshot: Snapshot, id: number): Found | null {
  const sides: [Side, Snapshot['bids']][] = [
    ['buy', snapshot.bids],
    ['sell', snapshot.asks],
  ]
  for (const [side, levels] of sides) {
    for (const level of levels) {
      const at = level.orders.findIndex((o) => o.id === id)
      if (at === -1) continue
      const ahead = level.orders.slice(0, at)
      return {
        order: level.orders[at],
        side,
        price: level.price,
        position: at + 1,
        of: level.orders.length + level.hidden_orders,
        aheadQty: ahead.reduce((sum, o) => sum + o.remaining, 0),
        aheadOrders: ahead.length,
      }
    }
  }
  return null
}
