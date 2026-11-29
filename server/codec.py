"""Wire format: JSON requests to commands.

Wrong *values* pass through raw so the engine rejects them (that is the reject
demo). Wrong *shapes* raise BadRequest (an HTTP 400, never an engine event).
"""

from typing import Any

from sim.generator import Cancel, Command, Limit, Market

from matching_engine.types import Side, StpPolicy

_FIELDS: dict[str, tuple[frozenset[str], frozenset[str]]] = {
    # command kind -> (required keys, optional keys)
    "limit": (frozenset({"side", "price", "qty"}), frozenset({"stp_id", "stp_policy"})),
    "market": (frozenset({"side", "qty"}), frozenset({"stp_id", "stp_policy"})),
    "cancel": (frozenset({"order_id"}), frozenset()),
}


class BadRequest(Exception):
    """The request is not shaped like a command."""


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
