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
            "hidden_orders": 0,
        }
    ]
    assert out["hidden_levels"] == {"bids": 0, "asks": 0}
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


def test_far_levels_are_dropped_and_counted() -> None:
    e = Engine()
    for price in range(1, 26):  # 25 bid levels; best bid is 25
        e.submit_limit_order(Side.BUY, price, 1)
    out = encode_snapshot(e.snapshot())
    assert [lv["price"] for lv in out["bids"]] == list(range(25, 5, -1))
    assert out["hidden_levels"] == {"bids": 5, "asks": 0}


def test_back_of_a_long_queue_is_dropped_but_total_stays_true() -> None:
    e = Engine()
    for _ in range(25):
        e.submit_limit_order(Side.SELL, 100, 2)
    (level,) = encode_snapshot(e.snapshot())["asks"]
    assert [o["id"] for o in level["orders"]] == list(range(1, 21))  # front kept
    assert level["hidden_orders"] == 5
    assert level["total"] == 50  # includes the hidden orders


def test_limits_are_overridable() -> None:
    e = Engine()
    for price in (1, 2, 3):
        e.submit_limit_order(Side.BUY, price, 1)
    out = encode_snapshot(e.snapshot(), max_levels=1, max_orders=1)
    assert [lv["price"] for lv in out["bids"]] == [3]
    assert out["hidden_levels"]["bids"] == 2
