"""Wire format: JSON requests to commands, and events/snapshots to JSON.

Wrong *values* pass through raw so the engine rejects them (that is the reject
demo). Wrong *shapes* raise BadRequest (an HTTP 400, never an engine event).
Responses use plain dicts; enums appear as their `.value` strings.
"""

from typing import Any, assert_never

from sim.generator import Cancel, Command, Limit, Market

from matching_engine.events import Cancelled, Event, Rejected, Rested, Trade
from matching_engine.types import LevelView, OrderView, Side, Snapshot, StpPolicy

MAX_LEVELS = 20
MAX_ORDERS_PER_LEVEL = 20

_FIELDS: dict[str, tuple[frozenset[str], frozenset[str]]] = {
    # command kind -> (required keys, optional keys)
    "limit": (frozenset({"side", "price", "qty"}), frozenset({"stp_id", "stp_policy"})),
    "market": (frozenset({"side", "qty"}), frozenset({"stp_id", "stp_policy"})),
    "cancel": (frozenset({"order_id"}), frozenset()),
}


class BadRequest(Exception):
    """The request is malformed; `index` is the offending command, if any."""

    def __init__(self, message: str, index: int | None = None) -> None:
        super().__init__(message)
        self.index = index


def _side(value: Any) -> Any:
    # Only the two exact spellings map; anything else reaches the engine raw.
    return (
        {"buy": Side.BUY, "sell": Side.SELL}.get(value, value)
        if isinstance(value, str)
        else value
    )


def _policy(value: Any) -> Any:
    if isinstance(value, str):
        return {p.value: p for p in StpPolicy}.get(value, value)
    return value


def decode_command(raw: object) -> Command:
    if not isinstance(raw, dict):
        raise BadRequest("command must be an object")
    kind = raw.get("type")
    if not isinstance(kind, str) or kind not in _FIELDS:
        raise BadRequest(f"unknown command type: {kind!r}")
    required, optional = _FIELDS[kind]
    keys = set(raw) - {"type"}
    if missing := required - keys:
        raise BadRequest(f"{kind}: missing {sorted(missing)}")
    if extra := keys - required - optional:
        raise BadRequest(f"{kind}: unknown {sorted(extra)}")
    if kind == "cancel":
        return Cancel(raw["order_id"])
    stp_id, stp_policy = raw.get("stp_id"), _policy(raw.get("stp_policy"))
    if kind == "limit":
        return Limit(_side(raw["side"]), raw["price"], raw["qty"], stp_id, stp_policy)
    return Market(_side(raw["side"]), raw["qty"], stp_id, stp_policy)


def encode_event(event: Event) -> dict[str, Any]:
    match event:
        case Trade():
            return {
                "type": "trade",
                "seq": event.seq,
                "price": event.price,
                "qty": event.qty,
                "resting_order_id": event.resting_order_id,
                "incoming_order_id": event.incoming_order_id,
                "aggressor_side": event.aggressor_side.value,
            }
        case Rested():
            return {
                "type": "rested",
                "seq": event.seq,
                "order_id": event.order_id,
                "side": event.side.value,
                "price": event.price,
                "remaining": event.remaining,
            }
        case Cancelled():
            return {
                "type": "cancelled",
                "seq": event.seq,
                "order_id": event.order_id,
                "remaining": event.remaining,
                "purpose": event.purpose.value,
            }
        case Rejected():
            return {"type": "rejected", "seq": event.seq, "reason": event.reason.value}
        case _:
            assert_never(event)


def _encode_order(order: OrderView) -> dict[str, Any]:
    return {
        "id": order.id,
        "remaining": order.remaining,
        "qty": order.qty,
        "stp_id": order.stp_id,
    }


def _encode_level(level: LevelView, max_orders: int) -> dict[str, Any]:
    shown = level.orders[:max_orders]  # queue front is kept; `total` stays true
    return {
        "price": level.price,
        "total": level.total,
        "orders": [_encode_order(order) for order in shown],
        "hidden_orders": len(level.orders) - len(shown),
    }


def encode_snapshot(
    snapshot: Snapshot,
    max_levels: int = MAX_LEVELS,
    max_orders: int = MAX_ORDERS_PER_LEVEL,
) -> dict[str, Any]:
    """Bound the payload: keep the best levels and queue fronts, count the rest."""
    return {
        "bids": [_encode_level(lv, max_orders) for lv in snapshot.bids[:max_levels]],
        "asks": [_encode_level(lv, max_orders) for lv in snapshot.asks[:max_levels]],
        "hidden_levels": {
            "bids": max(len(snapshot.bids) - max_levels, 0),
            "asks": max(len(snapshot.asks) - max_levels, 0),
        },
    }
