"""Engine.snapshot(): per-level FIFO queues as frozen, detached views (D-19)."""

import dataclasses

import pytest

from matching_engine.engine import Engine
from matching_engine.types import (
    OrderId,
    OrderView,
    Price,
    Quantity,
    Side,
    StpId,
    StpPolicy,
)


def test_empty_book_has_empty_sides() -> None:
    snap = Engine().snapshot()
    assert snap.bids == ()
    assert snap.asks == ()


def test_bids_best_first_asks_best_first() -> None:
    e = Engine()
    for price in (99, 101, 100):
        e.submit_limit_order(Side.BUY, price, 1)
    for price in (105, 103, 104):
        e.submit_limit_order(Side.SELL, price, 1)
    snap = e.snapshot()
    assert [lv.price for lv in snap.bids] == [101, 100, 99]
    assert [lv.price for lv in snap.asks] == [103, 104, 105]


def test_level_queue_is_fifo() -> None:
    e = Engine()
    e.submit_limit_order(Side.SELL, 100, 5)
    e.submit_limit_order(Side.SELL, 100, 3)
    (level,) = e.snapshot().asks
    assert [o.id for o in level.orders] == [1, 2]


def test_partial_fill_keeps_queue_position_and_reports_qty() -> None:
    e = Engine()
    e.submit_limit_order(Side.SELL, 100, 5)
    e.submit_limit_order(Side.SELL, 100, 3)
    e.submit_limit_order(Side.BUY, 100, 2)
    (level,) = e.snapshot().asks
    assert level.orders[0] == OrderView(
        id=OrderId(1), remaining=Quantity(3), qty=Quantity(5), stp_id=None
    )
    assert [o.id for o in level.orders] == [1, 2]


def test_stp_id_is_exposed() -> None:
    e = Engine()
    e.submit_limit_order(
        Side.BUY, 100, 4, stp_id=StpId(7), stp_policy=StpPolicy.CANCEL_NEWEST
    )
    (level,) = e.snapshot().bids
    assert level.orders[0].stp_id == 7


def test_level_totals_match_depth() -> None:
    e = Engine()
    e.submit_limit_order(Side.SELL, 100, 5)
    e.submit_limit_order(Side.SELL, 100, 3)
    e.submit_limit_order(Side.SELL, 102, 4)
    e.submit_limit_order(Side.BUY, 100, 2)
    snap = e.snapshot()
    assert [(lv.price, lv.total) for lv in snap.asks] == e.depth(Side.SELL)
    assert [(lv.price, lv.total) for lv in snap.bids] == e.depth(Side.BUY)


def test_cancelled_order_leaves_snapshot() -> None:
    e = Engine()
    e.submit_limit_order(Side.BUY, 100, 5)
    e.cancel(OrderId(1))
    assert e.snapshot().bids == ()


def test_views_are_frozen() -> None:
    e = Engine()
    e.submit_limit_order(Side.BUY, 100, 5)
    (level,) = e.snapshot().bids
    with pytest.raises(dataclasses.FrozenInstanceError):
        level.orders[0].remaining = Quantity(0)  # type: ignore[misc]
    with pytest.raises(dataclasses.FrozenInstanceError):
        level.price = Price(1)  # type: ignore[misc]


def test_snapshot_is_detached_from_the_live_book() -> None:
    e = Engine()
    e.submit_limit_order(Side.SELL, 100, 5)
    before = e.snapshot()
    e.submit_limit_order(Side.BUY, 100, 5)
    assert before.asks[0].orders[0].remaining == 5
    assert e.snapshot().asks == ()
