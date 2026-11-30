"""Stateless replay: build a fresh Engine, apply the commands, return the steps.

The server keeps no session. The client owns the history, and branching from an
earlier step is just sending that prefix plus a new command (the engine is a
deterministic function of its ordered commands).
"""

from typing import Any

from sim.dispatch import apply

from matching_engine.engine import Engine
from server.codec import BadRequest, decode_command, encode_event, encode_snapshot

# "all" encodes a snapshot per step, so its cost grows with commands x book size;
# "last" encodes one. Measured: 5,000 growing-book commands in "all" mode was a
# 706 MB response before snapshots were truncated.
MAX_COMMANDS_ALL = 300
MAX_COMMANDS_LAST = 5_000
_MODES = ("all", "last")


class RequestTooLarge(Exception):
    """More commands than the cap for the requested mode."""


def run(body: object) -> dict[str, Any]:
    if not isinstance(body, dict):
        raise BadRequest("body must be an object")
    if extra := set(body) - {"commands", "return"}:
        raise BadRequest(f"unknown keys {sorted(extra)}")
    raw_commands = body.get("commands")
    if not isinstance(raw_commands, list):
        raise BadRequest("commands must be a list")
    mode = body.get("return", "all")
    if mode not in _MODES:
        raise BadRequest(f"return must be one of {_MODES}")
    cap = MAX_COMMANDS_ALL if mode == "all" else MAX_COMMANDS_LAST
    if len(raw_commands) > cap:
        raise RequestTooLarge(f"at most {cap} commands with return={mode!r}")

    # Decode everything first: a bad command fails the request before any run.
    commands = []
    for index, raw in enumerate(raw_commands):
        try:
            commands.append(decode_command(raw))
        except BadRequest as err:
            raise BadRequest(str(err), index=index) from err

    engine = Engine()
    steps: list[dict[str, Any]] = []
    for index, (raw, command) in enumerate(zip(raw_commands, commands, strict=True)):
        events = apply(engine, command)
        if mode == "all" or index == len(commands) - 1:
            steps.append(
                {
                    "index": index,
                    "command": raw,
                    "events": [encode_event(e) for e in events],
                    "snapshot": encode_snapshot(engine.snapshot()),
                }
            )
    return {"steps": steps}
