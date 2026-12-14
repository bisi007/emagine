"""Shared test harness: a real HTTP server on a free port with a temp database."""

from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

from handoff.server import create_server


class ServiceTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self._tmp.name, "handoff.db")
        self.httpd = create_server(self.db_path, "127.0.0.1", 0)
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def tearDown(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()
        self._tmp.cleanup()

    def request(self, method: str, path: str, payload=None, raw: bytes | None = None):
        """Return (status, headers, body_bytes) without raising on HTTP errors."""
        data = raw if raw is not None else (
            json.dumps(payload).encode("utf-8") if payload is not None else None
        )
        req = urllib.request.Request(
            self.base + path,
            data=data,
            method=method,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req) as response:
                return response.status, response.headers, response.read()
        except urllib.error.HTTPError as error:
            return error.code, error.headers, error.read()

    def post(self, payload):
        status, _headers, body = self.request("POST", "/handoffs", payload)
        return status, json.loads(body)

    def get_json(self, path: str):
        status, _headers, body = self.request("GET", path)
        return status, json.loads(body)

    def add(self, author="alice", severity="info", summary="note", timestamp=None):
        payload = {"author": author, "severity": severity, "summary": summary}
        if timestamp:
            payload["timestamp"] = timestamp
        status, body = self.post(payload)
        self.assertEqual(status, 201, body)
        return body
