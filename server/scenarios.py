"""Hand-written lessons. Commands use the request format (see codec.py).

tests/server/test_scenarios.py pins the exact events of every step, so a caption
can only say what the engine really does. Order ids equal command sequence
numbers (rejects and cancels use one up too), which the captions rely on.
"""

from dataclasses import dataclass
from typing import Any

Command = dict[str, Any]


def _limit(side: str, price: int, qty: int, **stp: Any) -> Command:
    return {"type": "limit", "side": side, "price": price, "qty": qty, **stp}


def _market(side: str, qty: int) -> Command:
    return {"type": "market", "side": side, "qty": qty}


def _cancel(order_id: int) -> Command:
    return {"type": "cancel", "order_id": order_id}


@dataclass(frozen=True)
class Step:
    command: Command
    caption: str


@dataclass(frozen=True)
class Scenario:
    name: str
    title: str
    description: str
    steps: tuple[Step, ...]


SCENARIOS: tuple[Scenario, ...] = (
    Scenario(
        "starting-book",
        "Starting book",
        "A quiet book with a gap between the best bid and best ask.",
        (
            Step(_limit("sell", 101, 5), "Sell 5 @ 101 rests."),
            Step(_limit("sell", 101, 3), "Sell 3 @ 101 queues behind order 1."),
            Step(_limit("sell", 102, 4), "Sell 4 @ 102 opens a new level."),
            Step(_limit("sell", 103, 6), "Sell 6 @ 103 opens another."),
            Step(_limit("buy", 99, 4), "Buy 4 @ 99 rests below every ask."),
            Step(_limit("buy", 99, 2), "Buy 2 @ 99 queues behind order 5."),
            Step(_limit("buy", 98, 5), "Buy 5 @ 98 opens a new bid level."),
            Step(_limit("buy", 97, 3), "Buy 3 @ 97 opens another."),
        ),
    ),
    Scenario(
        "trades-at-resting-price",
        "Trades happen at the resting price",
        "The aggressor is willing to pay more, but the trade uses the resting "
        "order's price.",
        (
            Step(_limit("sell", 100, 5), "Sell 5 @ 100 rests."),
            Step(
                _limit("buy", 105, 3),
                "Buy 3 @ 105 crosses the ask and trades at 100, the resting "
                "order's price. Order 1 keeps 2.",
            ),
        ),
    ),
    Scenario(
        "partial-fill-keeps-spot",
        "A partial fill keeps its place in line",
        "Priority is price, then arrival time. Being partly filled does not "
        "send an order to the back.",
        (
            Step(_limit("sell", 100, 5), "Order 1 sells 5 @ 100."),
            Step(_limit("sell", 100, 3), "Order 2 sells 3 @ 100, behind order 1."),
            Step(
                _limit("buy", 100, 2),
                "Buy 2 @ 100 trades with order 1 only. Order 1 has 3 left and "
                "is still first in the queue.",
            ),
            Step(
                _limit("buy", 100, 4),
                "Buy 4 @ 100 fills the rest of order 1 (3), then 1 from order 2.",
            ),
        ),
    ),
    Scenario(
        "market-sweep",
        "A market order sweeps the book",
        "A market order takes the best price first and moves outward, each fill "
        "at that level's own price.",
        (
            Step(_limit("sell", 100, 2), "Sell 2 @ 100."),
            Step(_limit("sell", 101, 3), "Sell 3 @ 101."),
            Step(_limit("sell", 102, 4), "Sell 4 @ 102."),
            Step(
                _market("buy", 6),
                "Market buy 6 takes 2 @ 100, 3 @ 101, then 1 @ 102. Three "
                "trades, three prices.",
            ),
        ),
    ),
    Scenario(
        "market-remainder-cancelled",
        "A market order never rests",
        "A market order fills what it can. Whatever is left is cancelled, not "
        "added to the book.",
        (
            Step(_limit("sell", 100, 2), "Sell 2 @ 100 is the only liquidity."),
            Step(
                _market("buy", 5),
                "Market buy 5 takes the 2 available. The other 3 are cancelled "
                "(unfilled); nothing rests.",
            ),
        ),
    ),
    Scenario(
        "cancel-middle-of-queue",
        "Cancel from the middle of a queue",
        "Removing an order leaves everyone else's place in line untouched.",
        (
            Step(_limit("buy", 99, 1), "Order 1 bids 1 @ 99."),
            Step(_limit("buy", 99, 2), "Order 2 bids 2 @ 99."),
            Step(_limit("buy", 99, 3), "Order 3 bids 3 @ 99."),
            Step(
                _cancel(2),
                "Cancel order 2. The queue is now 1, 3. The cancel used up "
                "sequence number 4.",
            ),
            Step(
                _limit("sell", 99, 4),
                "Sell 4 @ 99 (order 5, since the cancel took 4) trades with "
                "order 1, then order 3.",
            ),
        ),
    ),
    Scenario(
        "stp-cancel-newest",
        "Self-trade prevention: cancel newest",
        "Orders in the same self-trade prevention group never trade. Cancel "
        "newest stops the incoming order and leaves the resting one alone.",
        (
            Step(
                _limit("sell", 100, 5, stp_id=1, stp_policy="cancel_newest"),
                "Sell 5 @ 100 in self-trade prevention group 1.",
            ),
            Step(
                _limit("buy", 100, 3, stp_id=1, stp_policy="cancel_newest"),
                "Buy 3 @ 100, also group 1, would trade with order 1. Instead "
                "the incoming order is cancelled. Order 1 is untouched.",
            ),
        ),
    ),
    Scenario(
        "stp-cancel-oldest",
        "Self-trade prevention: cancel oldest",
        "Cancel oldest removes the resting order in the same group, then the "
        "incoming order keeps matching.",
        (
            Step(
                _limit("sell", 100, 5, stp_id=1, stp_policy="cancel_oldest"),
                "Sell 5 @ 100 in self-trade prevention group 1.",
            ),
            Step(_limit("sell", 101, 2), "Sell 2 @ 101, no group."),
            Step(
                _limit("buy", 101, 3, stp_id=1, stp_policy="cancel_oldest"),
                "Buy 3 @ 101 in group 1. Order 1 is cancelled, not traded "
                "with. The buy then takes order 2 (2 @ 101) and rests the "
                "remaining 1.",
            ),
        ),
    ),
    Scenario(
        "rejects",
        "Invalid input is rejected, not ignored",
        "Every bad command gets an explicit reject with a reason, and still "
        "uses up a sequence number.",
        (
            Step(_limit("buy", 0, 1), "Price 0 is rejected: price_not_positive."),
            Step(
                {"type": "limit", "side": "buy", "price": 100, "qty": 1.5},
                "Quantity 1.5 is rejected: qty_not_integer.",
            ),
            Step(
                {"type": "limit", "side": "hold", "price": 100, "qty": 1},
                'Side "hold" is rejected: side_invalid.',
            ),
            Step(_cancel(99), "Cancelling an order that isn't resting is rejected."),
            Step(
                {**_limit("buy", 100, 1), "stp_id": 1},
                "A self-trade prevention group without a policy is rejected: "
                "stp_fields_mismatch.",
            ),
            Step(
                _limit("sell", 100, 1),
                "A valid order is accepted as order 6. The five rejects used "
                "sequence numbers 1 to 5.",
            ),
        ),
    ),
)


def scenarios() -> list[dict[str, Any]]:
    return [
        {
            "name": s.name,
            "title": s.title,
            "description": s.description,
            "steps": [{"command": st.command, "caption": st.caption} for st in s.steps],
        }
        for s in SCENARIOS
    ]
