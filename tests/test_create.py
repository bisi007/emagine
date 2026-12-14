"""Acceptance tests for specs/handoff-create.md (Task 1).

Run with: python -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

from handoff.server import create_server


class CreateHandoffTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self._tmp.name, "handoff.db")
        self.httpd = create_server(self.db_path, "127.0.0.1", 0)
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()
        self._tmp.cleanup()

    def post(self, payload, raw: bytes | None = None):
        body = raw if raw is not None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            self.base + "/handoffs",
            data=body,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read())

    def row_count(self) -> int:
        return self.httpd.store.count()

    # AC-HANDOFF-CREATE-1
    def test_valid_payload_is_stored_with_stable_id(self) -> None:
        status, body = self.post(
            {
                "author": "alice",
                "severity": "warning",
                "summary": "Deploy is half done; check the queue first.",
                "timestamp": "2026-12-14T08:00:00Z",
            }
        )
        self.assertEqual(status, 201)
        self.assertIsInstance(body["id"], int)
        self.assertEqual(body["author"], "alice")
        self.assertEqual(body["severity"], "warning")
        self.assertEqual(body["timestamp"], "2026-12-14T08:00:00.000000Z")
        self.assertEqual(self.row_count(), 1)

    def test_entry_survives_restart(self) -> None:
        self.post({"author": "alice", "severity": "info", "summary": "Note"})
        self.httpd.shutdown()
        self.httpd.server_close()

        reopened = create_server(self.db_path, "127.0.0.1", 0)
        try:
            self.assertEqual(reopened.store.count(), 1)
        finally:
            reopened.server_close()
        self.httpd = create_server(self.db_path, "127.0.0.1", 0)
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def test_default_timestamp_is_set_when_omitted(self) -> None:
        status, body = self.post({"author": "bob", "severity": "critical", "summary": "Outage"})
        self.assertEqual(status, 201)
        self.assertTrue(body["timestamp"].endswith("Z"))

    # AC-HANDOFF-CREATE-2
    def test_missing_required_fields_are_rejected_without_storing(self) -> None:
        status, body = self.post({"severity": "info"})
        self.assertEqual(status, 400)
        self.assertEqual(body["error"], "validation_failed")
        fields = {detail["field"] for detail in body["details"]}
        self.assertEqual(fields, {"author", "summary"})
        self.assertEqual(self.row_count(), 0)

    def test_blank_required_field_is_rejected(self) -> None:
        status, body = self.post({"author": "   ", "severity": "info", "summary": "x"})
        self.assertEqual(status, 400)
        self.assertIn("author", {detail["field"] for detail in body["details"]})
        self.assertEqual(self.row_count(), 0)

    def test_overlong_summary_is_rejected(self) -> None:
        status, body = self.post(
            {"author": "a", "severity": "info", "summary": "x" * 501}
        )
        self.assertEqual(status, 400)
        self.assertIn("summary", {detail["field"] for detail in body["details"]})
        self.assertEqual(self.row_count(), 0)

    def test_non_object_body_is_rejected(self) -> None:
        status, body = self.post(None, raw=b"[1, 2, 3]")
        self.assertEqual(status, 400)
        self.assertEqual(body["error"], "invalid_json")
        self.assertEqual(self.row_count(), 0)

    def test_malformed_json_is_rejected(self) -> None:
        status, body = self.post(None, raw=b"{not json")
        self.assertEqual(status, 400)
        self.assertEqual(body["error"], "invalid_json")
        self.assertEqual(self.row_count(), 0)

    # AC-HANDOFF-CREATE-3
    def test_invalid_severity_is_rejected(self) -> None:
        for bad in ("urgent", "INFO", "", None, 3):
            with self.subTest(severity=bad):
                status, body = self.post(
                    {"author": "a", "severity": bad, "summary": "s"}
                )
                self.assertEqual(status, 400)
                self.assertIn("severity", {detail["field"] for detail in body["details"]})
        self.assertEqual(self.row_count(), 0)


if __name__ == "__main__":
    unittest.main()
