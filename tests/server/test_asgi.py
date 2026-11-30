"""ASGI adapter (Vercel services): same answers as route(), bounded bodies, lifespan."""

import asyncio
import json
from typing import Any

import pytest
from server.app import MAX_BODY, route
from server.asgi import app

Message = dict[str, Any]


def call(
    method: str,
    path: str,
    chunks: list[bytes] | None = None,
    headers: list[tuple[bytes, bytes]] | None = None,
    receive_override: Any = None,
) -> list[Message]:
    """Drive the app once; return every message it sent."""
    parts = chunks or [b""]
    queue = [
        {"type": "http.request", "body": part, "more_body": i < len(parts) - 1}
        for i, part in enumerate(parts)
    ]
    sent: list[Message] = []

    async def receive() -> Message:
        return queue.pop(0)

    async def send(message: Message) -> None:
        sent.append(message)

    scope = {
        "type": "http",
        "method": method,
        "path": path,
        "query_string": b"",
        "headers": headers or [],
    }
    asyncio.run(app(scope, receive_override or receive, send))
    return sent


def answer(sent: list[Message]) -> tuple[int, dict[str, bytes], Any]:
    start, body = sent
    assert (start["type"], body["type"]) == (
        "http.response.start",
        "http.response.body",
    )
    return start["status"], dict(start["headers"]), json.loads(body["body"])


def test_scenarios_listing_with_json_headers() -> None:
    status, headers, payload = answer(call("GET", "/api/scenarios"))
    assert status == 200
    assert headers[b"content-type"] == b"application/json; charset=utf-8"
    assert headers[b"cache-control"] == b"no-store"
    assert int(headers[b"content-length"]) > 0
    assert payload["scenarios"][0]["name"] == "starting-book"


def test_body_may_arrive_in_several_chunks() -> None:
    commands = [{"type": "limit", "side": "buy", "price": 100, "qty": 1}]
    raw = json.dumps({"commands": commands}).encode()
    pieces = [raw[:7], raw[7:20], raw[20:]]
    status, _, payload = answer(call("POST", "/api/run", pieces))
    assert (status, payload) == route("POST", "/api/run", raw)


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("POST", "/api/run", b"{"),
        ("POST", "/api/run", b'{"commands": [NaN]}'),
        ("GET", "/api/run", b""),
        ("GET", "/api/nope", b""),
        ("POST", "/api/scenarios", b""),
    ],
)
def test_same_status_and_payload_as_route(method: str, path: str, body: bytes) -> None:
    status, _, payload = answer(call(method, path, [body]))
    assert (status, payload) == route(method, path, body)


def test_declared_oversize_body_is_refused_without_reading_it() -> None:
    async def receive() -> Message:
        raise AssertionError("the body must not be read")

    headers = [(b"content-length", str(MAX_BODY + 1).encode())]
    status, _, payload = answer(
        call("POST", "/api/run", headers=headers, receive_override=receive)
    )
    assert status == 413
    assert "body over" in payload["error"]


def test_undeclared_oversize_body_is_cut_off_while_reading() -> None:
    chunk = b"x" * (MAX_BODY // 2 + 1)
    status, _, _ = answer(call("POST", "/api/run", [chunk, chunk, b"never read"]))
    assert status == 413


def test_a_client_that_disconnects_gets_no_response() -> None:
    async def receive() -> Message:
        return {"type": "http.disconnect"}

    assert call("POST", "/api/run", receive_override=receive) == []


def test_lifespan_startup_and_shutdown_are_acknowledged() -> None:
    incoming = [{"type": "lifespan.startup"}, {"type": "lifespan.shutdown"}]
    sent: list[Message] = []

    async def receive() -> Message:
        return incoming.pop(0)

    async def send(message: Message) -> None:
        sent.append(message)

    asyncio.run(app({"type": "lifespan"}, receive, send))
    assert [m["type"] for m in sent] == [
        "lifespan.startup.complete",
        "lifespan.shutdown.complete",
    ]


def test_websockets_are_refused() -> None:
    sent: list[Message] = []

    async def receive() -> Message:
        return {"type": "websocket.connect"}

    async def send(message: Message) -> None:
        sent.append(message)

    asyncio.run(app({"type": "websocket"}, receive, send))
    assert [m["type"] for m in sent] == ["websocket.close"]
