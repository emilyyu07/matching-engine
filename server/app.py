"""HTTP layer: strict JSON in, `route()` as the pure core, a thin stdlib handler.

`Handler` serves the API only, so the same class can be a serverless function.
`LocalHandler` adds static files for `python -m server`.
"""

import argparse
import json
import math
import mimetypes
import sys
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from server.codec import BadRequest
from server.runner import RequestTooLarge, run
from server.scenarios import scenarios

MAX_BODY = 1_000_000  # 5,000 commands are about 0.5 MB
MAX_SAFE_INT = 2**53 - 1  # beyond this, JavaScript silently rounds
DIST = Path(__file__).resolve().parent.parent / "web" / "dist"

Response = tuple[int, dict[str, Any]]


def _reject_constant(name: str) -> Any:
    raise BadRequest(f"{name} is not valid JSON")


def _parse_int(text: str) -> int:
    try:
        value = int(text)
    except ValueError as err:  # more digits than Python allows
        raise BadRequest("integer outside the safe range") from err
    if abs(value) > MAX_SAFE_INT:
        raise BadRequest("integer outside the safe range")
    return value


def _parse_float(text: str) -> float:
    value = float(text)
    if not math.isfinite(value):  # e.g. 1e999
        raise BadRequest("number is not finite")
    return value


def parse_body(raw: bytes) -> object:
    """Strict JSON: what we accept is exactly what we can safely echo back."""
    try:
        return json.loads(
            raw.decode("utf-8"),
            parse_int=_parse_int,
            parse_float=_parse_float,
            parse_constant=_reject_constant,
        )
    except (ValueError, RecursionError) as err:
        raise BadRequest("body is not valid JSON") from err


def route(method: str, path: str, body: bytes) -> Response:
    path = urlsplit(path).path
    try:
        if path == "/api/run":
            if method != "POST":
                return 405, {"error": "use POST"}
            return 200, run(parse_body(body))
        if path == "/api/scenarios":
            if method != "GET":
                return 405, {"error": "use GET"}
            return 200, {"scenarios": scenarios()}
        return 404, {"error": "not found"}
    except BadRequest as err:
        payload: dict[str, Any] = {"error": str(err)}
        if err.index is not None:
            payload["index"] = err.index
        return 400, payload
    except RequestTooLarge as err:
        return 413, {"error": str(err)}
    except Exception:  # the engine never raises (SPEC), so this is a bug
        traceback.print_exc(file=sys.stderr)
        return 500, {"error": "internal error"}


class Handler(BaseHTTPRequestHandler):
    server_version = "matching-engine-demo"
    timeout = 10  # a stalled client can't hold a thread forever

    def _send(self, status: int, body: bytes, content_type: str, cache: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        # allow_nan=False: a stray NaN becomes an error, never invalid JSON.
        body = json.dumps(payload, allow_nan=False).encode()
        self._send(status, body, "application/json; charset=utf-8", "no-store")

    def _read_body(self) -> bytes | None:
        """Validate Content-Length before reading a byte; None means answered."""
        header = self.headers.get("Content-Length")
        if header is None:
            self._send_json(411, {"error": "Content-Length required"})
        elif not (header.isascii() and header.isdigit()):
            self._send_json(400, {"error": "invalid Content-Length"})
        elif int(header) > MAX_BODY:
            self._send_json(413, {"error": f"body over {MAX_BODY} bytes"})
        else:
            return self.rfile.read(int(header))
        return None

    def do_GET(self) -> None:
        self._send_json(*route("GET", self.path, b""))

    def do_POST(self) -> None:
        body = self._read_body()
        if body is not None:
            self._send_json(*route("POST", self.path, body))


class LocalHandler(Handler):
    """API plus the built UI; unknown extensionless paths fall back to index.html."""

    dist = DIST

    def do_GET(self) -> None:
        if urlsplit(self.path).path.startswith("/api/"):
            super().do_GET()
        else:
            self._static()

    def _static(self) -> None:
        root = self.dist.resolve()
        if not (root / "index.html").is_file():
            self._text(404, "UI not built. Run `npm run build` in web/.")
            return
        requested = unquote(urlsplit(self.path).path)
        try:
            target = (root / requested.lstrip("/")).resolve()
        except ValueError:  # embedded NUL
            self._text(404, "not found")
            return
        if not target.is_relative_to(root):
            self._text(404, "not found")
        elif target.is_file():
            self._file(target)
        elif "." not in Path(requested).name:
            self._file(root / "index.html")
        else:
            self._text(404, "not found")

    def _file(self, path: Path) -> None:
        kind = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if kind.startswith("text/"):
            kind += "; charset=utf-8"
        self._send(200, path.read_bytes(), kind, "no-cache")

    def _text(self, status: int, message: str) -> None:
        self._send(status, message.encode(), "text/plain; charset=utf-8", "no-store")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)
    with ThreadingHTTPServer((args.host, args.port), LocalHandler) as httpd:
        print(f"serving on http://{args.host}:{args.port}  (Ctrl-C to stop)")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print()
    return 0
