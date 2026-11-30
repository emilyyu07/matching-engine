"""The deployed API must not need tests/ or reference/ (a bundle may leave them out)."""

import subprocess
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent

# Fresh interpreter: `tests` and `reference` cannot be imported at all, then serve a
# real request through the ASGI entrypoint.
PROBE = textwrap.dedent(
    """
    import asyncio, json, sys
    sys.modules["tests"] = None        # an import of either raises ImportError
    sys.modules["reference"] = None
    sys.path[:0] = [sys.argv[1]]

    import server.asgi as asgi

    async def call(method, path, body=b""):
        sent = []
        queue = [{"type": "http.request", "body": body, "more_body": False}]
        async def receive(): return queue.pop(0)
        async def send(message): sent.append(message)
        scope = {"type": "http", "method": method, "path": path, "headers": []}
        await asgi.app(scope, receive, send)
        return sent[0]["status"], json.loads(sent[1]["body"])

    print(asyncio.run(call("GET", "/api/scenarios"))[0])
    commands = [
        {"type": "limit", "side": "sell", "price": 100, "qty": 5},
        {"type": "limit", "side": "buy", "price": 101, "qty": 3},
    ]
    body = json.dumps({"commands": commands, "return": "last"}).encode()
    status, payload = asyncio.run(call("POST", "/api/run", body))
    print(status, [e["type"] for e in payload["steps"][0]["events"]])
    """
)


def test_the_api_runs_without_tests_or_reference() -> None:
    result = subprocess.run(
        [sys.executable, "-c", PROBE, str(ROOT)],
        capture_output=True,
        text=True,
        cwd=ROOT,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.split("\n")[:2] == ["200", "200 ['trade']"]


def test_replay_still_exposes_apply_for_existing_callers() -> None:
    import sim.dispatch
    import sim.replay

    assert sim.replay.apply is sim.dispatch.apply
