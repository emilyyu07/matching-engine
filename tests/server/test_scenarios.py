"""Scenarios: every command is valid input, agrees with the reference engine, and
produces exactly the events its caption claims (pinned below, derived by hand)."""

import json
from typing import Any

import pytest
from server.codec import decode_command
from server.runner import MAX_COMMANDS_ALL, run
from server.scenarios import SCENARIOS, scenarios
from sim.replay import check

Sig = tuple[Any, ...]


def _sig(event: dict[str, Any]) -> Sig:
    match event["type"]:
        case "trade":
            return (
                "trade",
                event["price"],
                event["qty"],
                event["resting_order_id"],
                event["incoming_order_id"],
            )
        case "rested":
            return (
                "rested",
                event["order_id"],
                event["side"],
                event["price"],
                event["remaining"],
            )
        case "cancelled":
            return (
                "cancelled",
                event["order_id"],
                event["remaining"],
                event["purpose"],
            )
        case _:
            return ("rejected", event["reason"])


# name -> per step: the events that command must emit
PINNED: dict[str, list[list[Sig]]] = {
    "starting-book": [
        [("rested", 1, "sell", 101, 5)],
        [("rested", 2, "sell", 101, 3)],
        [("rested", 3, "sell", 102, 4)],
        [("rested", 4, "sell", 103, 6)],
        [("rested", 5, "buy", 99, 4)],
        [("rested", 6, "buy", 99, 2)],
        [("rested", 7, "buy", 98, 5)],
        [("rested", 8, "buy", 97, 3)],
    ],
    "trades-at-resting-price": [
        [("rested", 1, "sell", 100, 5)],
        [("trade", 100, 3, 1, 2)],
    ],
    "partial-fill-keeps-spot": [
        [("rested", 1, "sell", 100, 5)],
        [("rested", 2, "sell", 100, 3)],
        [("trade", 100, 2, 1, 3)],
        [("trade", 100, 3, 1, 4), ("trade", 100, 1, 2, 4)],
    ],
    "market-sweep": [
        [("rested", 1, "sell", 100, 2)],
        [("rested", 2, "sell", 101, 3)],
        [("rested", 3, "sell", 102, 4)],
        [("trade", 100, 2, 1, 4), ("trade", 101, 3, 2, 4), ("trade", 102, 1, 3, 4)],
    ],
    "market-remainder-cancelled": [
        [("rested", 1, "sell", 100, 2)],
        [("trade", 100, 2, 1, 2), ("cancelled", 2, 3, "unfilled")],
    ],
    "cancel-middle-of-queue": [
        [("rested", 1, "buy", 99, 1)],
        [("rested", 2, "buy", 99, 2)],
        [("rested", 3, "buy", 99, 3)],
        [("cancelled", 2, 2, "requested")],
        [("trade", 99, 1, 1, 5), ("trade", 99, 3, 3, 5)],
    ],
    "stp-cancel-newest": [
        [("rested", 1, "sell", 100, 5)],
        [("cancelled", 2, 3, "self_trade_prevented")],
    ],
    "stp-cancel-oldest": [
        [("rested", 1, "sell", 100, 5)],
        [("rested", 2, "sell", 101, 2)],
        [
            ("cancelled", 1, 5, "self_trade_prevented"),
            ("trade", 101, 2, 2, 3),
            ("rested", 3, "buy", 101, 1),
        ],
    ],
    "rejects": [
        [("rejected", "price_not_positive")],
        [("rejected", "qty_not_integer")],
        [("rejected", "side_invalid")],
        [("rejected", "order_not_resting")],
        [("rejected", "stp_fields_mismatch")],
        [("rested", 6, "sell", 100, 1)],
    ],
}


def test_every_scenario_is_pinned_and_vice_versa() -> None:
    assert {s.name for s in SCENARIOS} == set(PINNED)
    assert len({s.name for s in SCENARIOS}) == len(SCENARIOS)


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s.name)
def test_events_are_exactly_what_the_scenario_claims(scenario: Any) -> None:
    body = {"commands": [step.command for step in scenario.steps]}
    steps = run(body)["steps"]
    got = [[_sig(e) for e in step["events"]] for step in steps]
    assert got == PINNED[scenario.name]


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s.name)
def test_engine_reference_and_invariants_agree(scenario: Any) -> None:
    commands = [decode_command(step.command) for step in scenario.steps]
    assert check(commands) is None


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s.name)
def test_shape_and_size(scenario: Any) -> None:
    assert scenario.title and scenario.description
    assert 0 < len(scenario.steps) <= MAX_COMMANDS_ALL
    if scenario.name != "starting-book":
        assert all(step.caption.strip() for step in scenario.steps)


def test_partial_fill_keeps_the_front_of_the_queue() -> None:
    scenario = next(s for s in SCENARIOS if s.name == "partial-fill-keeps-spot")
    steps = run({"commands": [s.command for s in scenario.steps]})["steps"]
    queue = steps[2]["snapshot"]["asks"][0]["orders"]  # after the 2-lot fill
    assert [(o["id"], o["remaining"]) for o in queue] == [(1, 3), (2, 3)]
    queue = steps[3]["snapshot"]["asks"][0]["orders"]  # order 1 gone, 2 partly filled
    assert [(o["id"], o["remaining"]) for o in queue] == [(2, 2)]


def test_cancel_in_the_middle_keeps_the_others_in_order() -> None:
    scenario = next(s for s in SCENARIOS if s.name == "cancel-middle-of-queue")
    steps = run({"commands": [s.command for s in scenario.steps]})["steps"]
    queue = steps[3]["snapshot"]["bids"][0]["orders"]
    assert [o["id"] for o in queue] == [1, 3]


def test_listing_is_plain_json() -> None:
    listing = scenarios()
    assert json.loads(json.dumps(listing)) == listing
    assert [s["name"] for s in listing] == [s.name for s in SCENARIOS]
    assert set(listing[0]) == {"name", "title", "description", "steps"}
    assert set(listing[0]["steps"][0]) == {"command", "caption"}
