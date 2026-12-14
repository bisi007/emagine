"""HTTP API for the Shift Handoff Log (standard library only)."""

from __future__ import annotations

import json
import logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

from .briefing import build_briefing, render_markdown
from .store import HandoffStore
from .validation import (
    InvalidBody,
    ValidationError,
    format_instant,
    validate_briefing_query,
    validate_create,
    validate_list_query,
)

LOGGER = logging.getLogger("handoff")
MAX_BODY_BYTES = 64 * 1024
STATIC_DIR = Path(__file__).parent / "static"
# The UI only needs same-origin script, style, and fetch calls.
CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self'; "
    "connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
)


class _BadRequest(Exception):
    def __init__(self, status: int, body: dict[str, Any]):
        super().__init__(body.get("error", "bad request"))
        self.status = status
        self.body = body


def make_handler(store: HandoffStore) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        server_version = "HandoffLog/1.0"

        # -- helpers -------------------------------------------------------
        def _send(
            self,
            status: int,
            body: bytes,
            content_type: str,
            extra_headers: dict[str, str] | None = None,
        ) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            for name, value in (extra_headers or {}).items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

        def _send_json(self, status: int, payload: Any) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self._send(status, body, "application/json; charset=utf-8")

        def _read_json_body(self) -> Any:
            try:
                length = int(self.headers.get("Content-Length", ""))
            except ValueError:
                raise _BadRequest(400, {"error": "invalid_json"}) from None
            if length < 0:
                raise _BadRequest(400, {"error": "invalid_json"})
            if length > MAX_BODY_BYTES:
                raise _BadRequest(413, {"error": "body_too_large"})
            raw = self.rfile.read(length)
            try:
                return json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                raise _BadRequest(400, {"error": "invalid_json"}) from None

        def _dispatch(self, routes: dict[str, Any]) -> None:
            path = urlsplit(self.path).path
            try:
                handler = routes.get(path)
                if handler is None:
                    self._send_json(404, {"error": "not_found"})
                    return
                handler(urlsplit(self.path).query)
            except _BadRequest as error:
                self._send_json(error.status, error.body)
            except Exception:  # noqa: BLE001 - never leak internals to clients
                LOGGER.exception("unhandled error for %s %s", self.command, self.path)
                self._send_json(500, {"error": "internal_error"})

        # -- routes --------------------------------------------------------
        def _create_handoff(self, _query: str) -> None:
            try:
                clean = validate_create(self._read_json_body())
            except InvalidBody:
                self._send_json(400, {"error": "invalid_json"})
                return
            except ValidationError as error:
                self._send_json(
                    400, {"error": "validation_failed", "details": error.details}
                )
                return
            self._send_json(201, store.create(clean))

        def _list_handoffs(self, query: str) -> None:
            params = parse_qs(query, keep_blank_values=True)
            try:
                clean = validate_list_query(params)
            except ValidationError as error:
                self._send_json(
                    400, {"error": "validation_failed", "details": error.details}
                )
                return
            items = store.find(**clean)
            self._send_json(200, {"items": items, "limit": clean["limit"]})

        def _briefing(self, query: str) -> None:
            params = parse_qs(query, keep_blank_values=True)
            try:
                clean = validate_briefing_query(params)
            except ValidationError as error:
                self._send_json(
                    400, {"error": "validation_failed", "details": error.details}
                )
                return
            entries = store.find(
                since=format_instant(clean["since"]),
                until=format_instant(clean["until"]),
                limit=-1,
                oldest_first=True,
            )
            briefing = build_briefing(entries, clean["since"], clean["until"])
            if clean["format"] == "json":
                self._send_json(200, briefing)
            else:
                self._send(
                    200,
                    render_markdown(briefing).encode("utf-8"),
                    "text/markdown; charset=utf-8",
                )

        def _asset(self, filename: str, content_type: str):
            def serve(_query: str) -> None:
                body = (STATIC_DIR / filename).read_bytes()
                headers = {"Content-Security-Policy": CSP} if filename == "index.html" else None
                self._send(200, body, content_type, headers)

            return serve

        def _health(self, _query: str) -> None:
            self._send_json(200, {"status": "ok"})

        def _method_not_allowed(self) -> None:
            self._send_json(405, {"error": "method_not_allowed"})

        # -- verbs ---------------------------------------------------------
        def do_GET(self) -> None:  # noqa: N802
            self._dispatch(
                {
                    "/": self._asset("index.html", "text/html; charset=utf-8"),
                    "/app.js": self._asset("app.js", "text/javascript; charset=utf-8"),
                    "/style.css": self._asset("style.css", "text/css; charset=utf-8"),
                    "/health": self._health,
                    "/handoffs": self._list_handoffs,
                    "/briefing": self._briefing,
                }
            )

        def do_POST(self) -> None:  # noqa: N802
            if urlsplit(self.path).path == "/handoffs":
                self._dispatch({"/handoffs": self._create_handoff})
            else:
                self._dispatch({})

        def do_PUT(self) -> None:  # noqa: N802
            self._method_not_allowed()

        def do_DELETE(self) -> None:  # noqa: N802
            self._method_not_allowed()

        def do_PATCH(self) -> None:  # noqa: N802
            self._method_not_allowed()

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            LOGGER.info("%s - %s", self.address_string(), format % args)

    return Handler


def create_server(db_path: str, host: str = "127.0.0.1", port: int = 8080):
    """Build (but do not start) the HTTP server. ``port=0`` picks a free port."""
    store = HandoffStore(db_path)
    httpd = ThreadingHTTPServer((host, port), make_handler(store))
    httpd.store = store  # type: ignore[attr-defined]
    return httpd
