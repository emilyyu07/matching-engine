"""run(): a stateless replay of a command list into per-step results (D1)."""

import json
from typing import Any

import pytest
from server.codec import BadRequest, encode_event
from server.runner import MAX_COMMANDS_ALL, MAX_COMMANDS_LAST, RequestTooLarge, run

from matching_engine.engine import Engine
from matching_engine.types import Side

SELL = {"type": "limit", "side": "sell", "price": 100, "qty": 5}
BUY = {"type": "limit", "side": "buy", "price": 101, "qty": 3}
CANCEL_1 = {"type": "cancel", "order_id": 1}


def test_no_commands_gives_no_steps() -> None:
    assert run({"commands": []}) == {"steps": []}


def test_all_mode_has_one_step_per_command() -> None:
    steps = run({"commands": [SELL, BUY]})["steps"]
    assert [s["index"] for s in steps] == [0, 1]
    assert steps[0]["command"] == SELL
    assert [e["type"] for e in steps[0]["events"]] == ["rested"]
    assert [e["type"] for e in steps[1]["events"]] == ["trade"]
    assert steps[0]["snapshot"]["asks"][0]["orders"][0]["remaining"] == 5
    assert steps[1]["snapshot"]["asks"][0]["orders"][0]["remaining"] == 2


def test_last_mode_returns_only_the_final_step() -> None:
    full = run({"commands": [SELL, BUY, CANCEL_1]})["steps"]
    last = run({"commands": [SELL, BUY, CANCEL_1], "return": "last"})["steps"]
    assert last == [full[-1]]


def test_events_match_a_direct_engine_run() -> None:
    engine = Engine()
    engine.submit_limit_order(Side.SELL, 100, 5)
    want = [encode_event(e) for e in engine.submit_limit_order(Side.BUY, 101, 3)]
    assert run({"commands": [SELL, BUY]})["steps"][1]["events"] == want


def test_same_input_gives_byte_identical_output() -> None:
    body = {"commands": [SELL, BUY, CANCEL_1]}
    assert json.dumps(run(body)) == json.dumps(run(body))


def test_a_prefix_replays_to_the_same_steps() -> None:
    # Branching: sending commands[0..k] again rebuilds exactly the first k steps.
    long = run({"commands": [SELL, SELL, BUY, CANCEL_1]})["steps"]
    short = run({"commands": [SELL, SELL]})["steps"]
    assert long[:2] == short


def test_engine_rejects_are_results_not_errors() -> None:
    bad = {"type": "limit", "side": "buy", "price": 0, "qty": 1}
    (step,) = run({"commands": [bad]})["steps"]
    assert step["events"] == [
        {"type": "rejected", "seq": 1, "reason": "price_not_positive"}
    ]


def test_malformed_command_reports_its_index() -> None:
    with pytest.raises(BadRequest) as info:
        run({"commands": [SELL, BUY, {"type": "amend"}]})
    assert info.value.index == 2


@pytest.mark.parametrize(
    "body",
    [
        [],
        {},
        {"commands": "nope"},
        {"commands": [], "return": "some"},
        {"commands": [], "extra": 1},
    ],
)
def test_malformed_body_is_bad_request(body: Any) -> None:
    with pytest.raises(BadRequest):
        run(body)


def test_cap_is_lower_for_all_mode_than_last_mode() -> None:
    assert MAX_COMMANDS_ALL < MAX_COMMANDS_LAST
    ok_all = [CANCEL_1] * MAX_COMMANDS_ALL
    assert len(run({"commands": ok_all})["steps"]) == MAX_COMMANDS_ALL
    with pytest.raises(RequestTooLarge):
        run({"commands": [*ok_all, CANCEL_1]})
    ok_last = [CANCEL_1] * MAX_COMMANDS_LAST
    assert len(run({"commands": ok_last, "return": "last"})["steps"]) == 1
    with pytest.raises(RequestTooLarge):
        run({"commands": [*ok_last, CANCEL_1], "return": "last"})
