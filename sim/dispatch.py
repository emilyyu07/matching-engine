"""Apply one command to an engine.

Kept light on purpose (no reference engine, no test helpers): the deployed API
imports this, and a serverless bundle may leave out `reference/` and `tests/`.
"""

from typing import Any, cast

from matching_engine.events import Event
from sim.generator import Cancel, Command, Limit, Market


def apply(engine: Any, cmd: Command) -> list[Event]:
    # `engine` is Any: invalid types are deliberate (SPEC rejects, never raises).
    match cmd:
        case Limit(side, price, qty, stp_id, stp_policy):
            return cast(
                "list[Event]",
                engine.submit_limit_order(
                    side, price, qty, stp_id=stp_id, stp_policy=stp_policy
                ),
            )
        case Market(side, qty, stp_id, stp_policy):
            return cast(
                "list[Event]",
                engine.submit_market_order(
                    side, qty, stp_id=stp_id, stp_policy=stp_policy
                ),
            )
        case Cancel(order_id):
            return cast("list[Event]", engine.cancel(order_id))
