"""HTTP layer: strict JSON in, status table, bounded bodies, safe static serving."""

import http.client
import json
import threading
from collections.abc import Iterator
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest
import server.app as app
from server.app import MAX_BODY, MAX_SAFE_INT, LocalHandler, route
from server.runner import MAX_COMMANDS_ALL

LIMIT = {"type": "limit", "side": "buy", "price": 100, "qty": 1}


def _post(body: str | bytes, path: str = "/api/run") -> tuple[int, dict[str, Any]]:
    raw = body.encode() if isinstance(body, str) else body
    return route("POST", path, raw)


def _strict(payload: dict[str, Any]) -> None:
    json.dumps(payload, allow_nan=False)  # raises if NaN/Infinity would be emitted


# --- route(): status table -------------------------------------------------------


def test_scenarios_listing() -> None:
    status, payload = route("GET", "/api/scenarios", b"")
    assert status == 200
    assert payload["scenarios"][0]["name"] == "starting-book"
    _strict(payload)


def test_run_roundtrip_is_deterministic() -> None:
    body = json.dumps({"commands": [LIMIT, {**LIMIT, "side": "sell"}]})
    first, second = _post(body), _post(body)
    assert first[0] == 200
    assert json.dumps(first[1]) == json.dumps(second[1])
    assert [e["type"] for e in first[1]["steps"][1]["events"]] == ["trade"]


def test_query_string_is_ignored() -> None:
    assert route("GET", "/api/scenarios?x=1", b"")[0] == 200


@pytest.mark.parametrize(
    ("method", "path", "status"),
    [
        ("GET", "/api/run", 405),
        ("POST", "/api/scenarios", 405),
        ("GET", "/api/nope", 404),
        ("POST", "/api/nope", 404),
        ("GET", "/elsewhere", 404),
    ],
)
def test_method_and_path_errors(method: str, path: str, status: int) -> None:
    assert route(method, path, b"")[0] == status


# --- strict JSON ---------------------------------------------------------------


@pytest.mark.parametrize(
    "body",
    [
        b"",
        b"{",
        b"\xff\xfe",  # not UTF-8
        b'{"commands": [NaN]}',
        b'{"commands": [Infinity]}',
        b'{"commands": [-Infinity]}',
        b'{"commands": [1e999]}',  # parses to inf
        b'{"commands": [' + b"9" * 5000 + b"]}",  # beyond Python's int digit limit
        b"[" * 100_000,  # nesting deep enough to exhaust the recursion limit
        b'{"commands": [], "extra": 1}',
        b"[]",
    ],
)
def test_bad_bodies_are_400(body: bytes) -> None:
    status, payload = _post(body)
    assert status == 400, payload
    assert payload["error"]
    _strict(payload)


def test_integers_must_be_exactly_representable_in_javascript() -> None:
    too_big = {**LIMIT, "price": MAX_SAFE_INT + 1}
    status, payload = _post(json.dumps({"commands": [too_big]}))
    assert status == 400
    assert "safe range" in payload["error"]
    assert (
        _post(json.dumps({"commands": [{**LIMIT, "price": -MAX_SAFE_INT - 1}]}))[0]
        == 400
    )
    biggest = {**LIMIT, "price": MAX_SAFE_INT}
    assert _post(json.dumps({"commands": [biggest]}))[0] == 200


def test_bad_command_reports_its_index() -> None:
    body = json.dumps({"commands": [LIMIT, LIMIT, {"type": "amend"}]})
    status, payload = _post(body)
    assert (status, payload["index"]) == (400, 2)


def test_wrong_values_are_still_engine_rejects_not_http_errors() -> None:
    bad = {"type": "limit", "side": "hold", "price": 1.5, "qty": True}
    status, payload = _post(json.dumps({"commands": [bad]}))
    assert status == 200
    assert payload["steps"][0]["events"][0]["type"] == "rejected"


def test_too_many_commands_is_413() -> None:
    body = json.dumps({"commands": [LIMIT] * (MAX_COMMANDS_ALL + 1)})
    status, payload = _post(body)
    assert status == 413
    _strict(payload)


def test_unexpected_exception_is_a_generic_500(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(_: object) -> dict[str, Any]:
        raise RuntimeError("secret internals")

    monkeypatch.setattr(app, "run", boom)
    status, payload = _post(json.dumps({"commands": []}))
    assert status == 500
    assert "secret" not in json.dumps(payload)


# --- real sockets ---------------------------------------------------------------


@pytest.fixture
def served(tmp_path: Path) -> Iterator[tuple[str, int]]:
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><title>ui</title>")
    (dist / "assets" / "app.js").write_text("console.log(1)")
    (tmp_path / "secret.txt").write_text("TOP-SECRET")
    handler = type("TestHandler", (LocalHandler,), {"dist": dist})
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(
        target=httpd.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True
    )
    thread.start()
    yield "127.0.0.1", httpd.server_address[1]
    httpd.shutdown()
    httpd.server_close()


def _request(
    served: tuple[str, int],
    method: str,
    path: str,
    body: bytes | None = None,
) -> tuple[int, http.client.HTTPMessage, bytes]:
    conn = http.client.HTTPConnection(*served, timeout=5)
    headers = {"Content-Type": "application/json"} if body is not None else {}
    conn.request(method, path, body=body, headers=headers)
    response = conn.getresponse()
    data = response.read()
    conn.close()
    return response.status, response.headers, data


def test_api_over_a_real_socket(served: tuple[str, int]) -> None:
    body = json.dumps({"commands": [LIMIT]}).encode()
    status, headers, data = _request(served, "POST", "/api/run", body)
    assert status == 200
    assert headers["Content-Type"] == "application/json; charset=utf-8"
    assert headers["Cache-Control"] == "no-store"
    assert json.loads(data)["steps"][0]["events"][0]["type"] == "rested"
    status, _, data = _request(served, "GET", "/api/scenarios")
    assert status == 200 and json.loads(data)["scenarios"]
    assert _request(served, "GET", "/api/run")[0] == 405
    assert _request(served, "GET", "/api/nope")[0] == 404


def test_post_without_content_length_is_411(served: tuple[str, int]) -> None:
    conn = http.client.HTTPConnection(*served, timeout=5)
    conn.putrequest("POST", "/api/run")
    conn.endheaders()
    assert conn.getresponse().status == 411
    conn.close()


@pytest.mark.parametrize(
    ("length", "status"), [("2000000", 413), ("abc", 400), ("-5", 400)]
)
def test_content_length_is_validated_before_reading(
    served: tuple[str, int], length: str, status: int
) -> None:
    conn = http.client.HTTPConnection(*served, timeout=5)
    conn.putrequest("POST", "/api/run")
    conn.putheader("Content-Length", length)
    conn.endheaders()  # no body is ever sent
    assert conn.getresponse().status == status
    conn.close()
    assert MAX_BODY < 2_000_000


def test_static_files_and_spa_fallback(served: tuple[str, int]) -> None:
    status, headers, data = _request(served, "GET", "/")
    assert status == 200 and b"<title>ui</title>" in data
    assert headers["Content-Type"].startswith("text/html")
    status, headers, data = _request(served, "GET", "/assets/app.js")
    assert status == 200 and data == b"console.log(1)"
    assert "javascript" in headers["Content-Type"]
    status, _, data = _request(served, "GET", "/some/client/route")
    assert status == 200 and b"<title>ui</title>" in data  # SPA fallback
    assert (
        _request(served, "GET", "/missing.js")[0] == 404
    )  # real files don't fall back


@pytest.mark.parametrize(
    "path",
    ["/../secret.txt", "/%2e%2e/secret.txt", "/assets/../../secret.txt", "/a%00b"],
)
def test_static_cannot_escape_the_dist_directory(
    served: tuple[str, int], path: str
) -> None:
    conn = http.client.HTTPConnection(*served, timeout=5)
    conn.putrequest("GET", path, skip_accept_encoding=True)  # sent unnormalised
    conn.endheaders()
    response = conn.getresponse()
    body = response.read()
    conn.close()
    assert b"TOP-SECRET" not in body
    assert response.status in (200, 404)  # 200 only as the SPA index fallback


def test_missing_ui_build_says_how_to_build_it(tmp_path: Path) -> None:
    handler = type("NoDist", (LocalHandler,), {"dist": tmp_path / "absent"})
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(
        target=httpd.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True
    ).start()
    try:
        status, _, data = _request(("127.0.0.1", httpd.server_address[1]), "GET", "/")
        assert status == 404 and b"npm run build" in data
    finally:
        httpd.shutdown()
        httpd.server_close()
