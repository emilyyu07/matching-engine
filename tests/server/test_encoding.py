"""Event and snapshot encoding: stable JSON shapes, enums as their values."""

import json

from server.codec import encode_event, encode_snapshot

from matching_engine.engine import Engine
from matching_engine.types import OrderId, Side, StpId, StpPolicy


def test_trade_and_rested_shapes() -> None:
    e = Engine()
    e.submit_limit_order(Side.SELL, 100, 5)
    events = e.submit_limit_order(Side.BUY, 101, 8)
    assert [encode_event(ev) for ev in events] == [
        {
            "type": "trade",
            "seq": 2,
            "price": 100,
            "qty": 5,
            "resting_order_id": 1,
            "incoming_order_id": 2,
            "aggressor_side": "buy",
        },
        {
            "type": "rested",
            "seq": 2,
            "order_id": 2,
            "side": "buy",
            "price": 101,
            "remaining": 3,
        },
    ]


def test_cancelled_shape_for_requested_and_unfilled() -> None:
    e = Engine()
    e.submit_limit_order(Side.BUY, 100, 5)
    requested = e.cancel(OrderId(1))
    unfilled = e.submit_market_order(Side.SELL, 2)
    assert encode_event(requested[0]) == {
        "type": "cancelled",
        "seq": 2,
        "order_id": 1,
        "remaining": 5,
        "purpose": "requested",
    }
    assert encode_event(unfilled[0])["purpose"] == "unfilled"


def test_self_trade_purpose_and_reject_shape() -> None:
    e = Engine()
    stp = {"stp_id": StpId(1), "stp_policy": StpPolicy.CANCEL_NEWEST}
    e.submit_limit_order(Side.SELL, 100, 5, **stp)
    stopped = e.submit_limit_order(Side.BUY, 100, 5, **stp)
    assert encode_event(stopped[0])["purpose"] == "self_trade_prevented"
    rejected = e.cancel(OrderId(99))
    assert encode_event(rejected[0]) == {
        "type": "rejected",
        "seq": 3,
        "reason": "order_not_resting",
    }


def test_snapshot_shape_and_totals() -> None:
    e = Engine()
    e.submit_limit_order(Side.SELL, 100, 5)
    e.submit_limit_order(
        Side.SELL, 100, 3, stp_id=StpId(2), stp_policy=StpPolicy.CANCEL_OLDEST
    )
    e.submit_limit_order(Side.BUY, 100, 2)
    e.submit_limit_order(Side.BUY, 98, 4)
    out = encode_snapshot(e.snapshot())
    assert out["asks"] == [
        {
            "price": 100,
            "total": 6,
            "orders": [
                {"id": 1, "remaining": 3, "qty": 5, "stp_id": None},
                {"id": 2, "remaining": 3, "qty": 3, "stp_id": 2},
            ],
        }
    ]
    assert [(lv["price"], lv["total"]) for lv in out["bids"]] == e.depth(Side.BUY)
    assert [(lv["price"], lv["total"]) for lv in out["asks"]] == e.depth(Side.SELL)


def test_output_is_plain_json() -> None:
    e = Engine()
    events = e.submit_limit_order(Side.SELL, 100, 5)
    payload = {
        "events": [encode_event(ev) for ev in events],
        "snapshot": encode_snapshot(e.snapshot()),
    }
    assert json.loads(json.dumps(payload)) == payload
