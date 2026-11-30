"""ASGI entry point for Vercel services: a thin adapter over `server.app.route()`.

Vercel's Python services take an ASGI app as `module:variable`. `route()` stays the
single place that decides status and payload, so this and the stdlib handler
(`python -m server`) cannot drift apart. No dependencies.
"""

import importlib.util
import json
import sys
from collections.abc import Awaitable, Callable, MutableMapping
from pathlib import Path
from typing import Any

# A serverless bundle may not install the `src/` layout package; make it importable.
if importlib.util.find_spec("matching_engine") is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from server.app import MAX_BODY, route

Scope = MutableMapping[str, Any]
Message = MutableMapping[str, Any]
Receive = Callable[[], Awaitable[Message]]
Send = Callable[[Message], Awaitable[None]]


class _TooLarge(Exception):
    pass


async def _respond(send: Send, status: int, payload: dict[str, Any]) -> None:
    try:
        # allow_nan=False: a stray NaN becomes an error, never invalid JSON.
        body = json.dumps(payload, allow_nan=False).encode()
    except ValueError:
        status, body = 500, b'{"error": "internal error"}'
    headers = [
        (b"content-type", b"application/json; charset=utf-8"),
        (b"content-length", str(len(body)).encode()),
        (b"cache-control", b"no-store"),
    ]
    await send({"type": "http.response.start", "status": status, "headers": headers})
    await send({"type": "http.response.body", "body": body})


def _declared_length(scope: Scope) -> int | None:
    for name, value in scope["headers"]:
        if name == b"content-length" and value.isdigit():
            return int(value)
    return None


async def _read_body(receive: Receive) -> bytes | None:
    """The whole body; None if the client left. Raises _TooLarge past MAX_BODY."""
    chunks: list[bytes] = []
    size = 0
    while True:
        message = await receive()
        if message["type"] == "http.disconnect":
            return None
        chunk = message.get("body", b"")
        size += len(chunk)
        if size > MAX_BODY:
            raise _TooLarge
        chunks.append(chunk)
        if not message.get("more_body", False):
            return b"".join(chunks)


async def _lifespan(receive: Receive, send: Send) -> None:
    while True:
        message = await receive()
        if message["type"] == "lifespan.startup":
            await send({"type": "lifespan.startup.complete"})
        elif message["type"] == "lifespan.shutdown":
            await send({"type": "lifespan.shutdown.complete"})
            return


async def app(scope: Scope, receive: Receive, send: Send) -> None:
    if scope["type"] == "lifespan":
        await _lifespan(receive, send)
        return
    if scope["type"] == "websocket":
        await send({"type": "websocket.close"})
        return
    if scope["type"] != "http":
        return

    too_large = {"error": f"body over {MAX_BODY} bytes"}
    declared = _declared_length(scope)
    if declared is not None and declared > MAX_BODY:
        await _respond(send, 413, too_large)  # refused before reading a byte
        return
    try:
        body = await _read_body(receive)
    except _TooLarge:
        await _respond(send, 413, too_large)
        return
    if body is None:
        return
    status, payload = route(scope["method"], scope["path"], body)
    await _respond(send, status, payload)
