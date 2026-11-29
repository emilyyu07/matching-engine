// Wire format of the server (server/codec.py). Keep in sync by hand.

export type Side = 'buy' | 'sell'

// Request values are `unknown` on purpose: the UI can send wrong values to
// show engine rejects. Only the *shape* must be right, or the server answers 400.
export type CommandRequest =
  | {
      type: 'limit'
      side: unknown
      price: unknown
      qty: unknown
      stp_id?: unknown
      stp_policy?: unknown
    }
  | { type: 'market'; side: unknown; qty: unknown; stp_id?: unknown; stp_policy?: unknown }
  | { type: 'cancel'; order_id: unknown }

export type CancelPurpose = 'requested' | 'unfilled' | 'self_trade_prevented'

export type TradeEvent = {
  type: 'trade'
  seq: number
  price: number
  qty: number
  resting_order_id: number
  incoming_order_id: number
  aggressor_side: Side
}
export type RestedEvent = {
  type: 'rested'
  seq: number
  order_id: number
  side: Side
  price: number
  remaining: number
}
export type CancelledEvent = {
  type: 'cancelled'
  seq: number
  order_id: number
  remaining: number
  purpose: CancelPurpose
}
export type RejectedEvent = { type: 'rejected'; seq: number; reason: string }
export type BookEvent = TradeEvent | RestedEvent | CancelledEvent | RejectedEvent

export type OrderView = {
  id: number
  remaining: number
  qty: number
  stp_id: number | null
}
export type LevelView = {
  price: number
  total: number // true level total, including hidden orders
  orders: OrderView[] // queue front first, possibly truncated
  hidden_orders: number
}
export type Snapshot = {
  bids: LevelView[] // best (highest) first
  asks: LevelView[] // best (lowest) first
  hidden_levels: { bids: number; asks: number }
}

export type Step = {
  index: number
  command: CommandRequest
  events: BookEvent[]
  snapshot: Snapshot
}

export type ScenarioStep = { command: CommandRequest; caption: string }
export type Scenario = {
  name: string
  title: string
  description: string
  steps: ScenarioStep[]
}

export type ReturnMode = 'all' | 'last'
