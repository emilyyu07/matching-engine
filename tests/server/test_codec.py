"""Request decoding: wrong values reach the engine, wrong shapes are BadRequest."""

from typing import Any

import pytest
from server.codec import BadRequest, decode_command
from sim.generator import Cancel, Limit, Market
from sim.replay import apply

from matching_engine.engine import Engine
from matching_engine.events import Rejected
from matching_engine.types import RejectReason, Side, StpPolicy


def test_decodes_a_full_limit_order() -> None:
    cmd = decode_command(
        {
            "type": "limit",
            "side": "buy",
            "price": 100,
            "qty": 5,
            "stp_id": 7,
            "stp_policy": "cancel_oldest",
        }
    )
    assert cmd == Limit(Side.BUY, 100, 5, 7, StpPolicy.CANCEL_OLDEST)


def test_stp_fields_default_to_none() -> None:
    assert decode_command({"type": "market", "side": "sell", "qty": 3}) == Market(
        Side.SELL, 3, None, None
    )


def test_decodes_cancel() -> None:
    assert decode_command({"type": "cancel", "order_id": 4}) == Cancel(4)


def test_unrecognised_values_pass_through_raw() -> None:
    cmd = decode_command(
        {"type": "limit", "side": "hold", "price": 1.5, "qty": True, "stp_policy": "x"}
    )
    assert isinstance(cmd, Limit)
    assert cmd.side == "hold"
    assert cmd.price == 1.5
    assert cmd.qty is True
    assert cmd.stp_policy == "x"


@pytest.mark.parametrize(
    "raw",
    [
        [],
        "limit",
        {},
        {"type": "amend"},
        {"type": "limit", "side": "buy", "price": 1},  # qty missing
        {"type": "cancel"},
        {"type": "cancel", "order_id": 1, "price": 5},  # unknown key
        {"type": "market", "side": "buy", "qty": 1, "quantity": 1},  # typo'd key
    ],
)
def test_malformed_shape_is_bad_request(raw: Any) -> None:
    with pytest.raises(BadRequest):
        decode_command(raw)


_REJECTS: list[tuple[dict[str, Any], RejectReason]] = [
    (
        {"type": "limit", "side": "hold", "price": 1, "qty": 1},
        RejectReason.SIDE_INVALID,
    ),
    (
        {"type": "limit", "side": "buy", "price": 1.5, "qty": 1},
        RejectReason.PRICE_NOT_INTEGER,
    ),
    (
        {"type": "limit", "side": "buy", "price": 0, "qty": 1},
        RejectReason.PRICE_NOT_POSITIVE,
    ),
    (
        {"type": "limit", "side": "buy", "price": 1, "qty": True},
        RejectReason.QTY_NOT_INTEGER,
    ),
    (
        {"type": "limit", "side": "buy", "price": 1, "qty": 0},
        RejectReason.QTY_NOT_POSITIVE,
    ),
    (
        {
            "type": "market",
            "side": "buy",
            "qty": 1,
            "stp_id": 1.5,
            "stp_policy": "cancel_newest",
        },
        RejectReason.STP_ID_INVALID,
    ),
    (
        {"type": "market", "side": "buy", "qty": 1, "stp_id": 1, "stp_policy": "nope"},
        RejectReason.STP_POLICY_INVALID,
    ),
    (
        {"type": "market", "side": "buy", "qty": 1, "stp_id": 1},
        RejectReason.STP_FIELDS_MISMATCH,
    ),
    ({"type": "cancel", "order_id": 99}, RejectReason.ORDER_NOT_RESTING),
]


@pytest.mark.parametrize(("raw", "reason"), _REJECTS)
def test_each_reject_reason_is_reachable_from_a_request(
    raw: dict[str, Any], reason: RejectReason
) -> None:
    events = apply(Engine(), decode_command(raw))
    assert [e.reason for e in events if isinstance(e, Rejected)] == [reason]
