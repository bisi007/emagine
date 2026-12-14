"""Acceptance tests for specs/handoff-export.md (Task 3)."""

from __future__ import annotations

import json
import unittest
from datetime import datetime, timedelta, timezone

from tests.support import ServiceTestCase

WINDOW = "since=2026-12-14T08:00:00Z&until=2026-12-14T12:00:00Z"


class ExportBriefingTests(ServiceTestCase):
    def markdown(self, query: str) -> tuple[int, str, str]:
        status, headers, body = self.request("GET", "/briefing?" + query)
        return status, headers.get("Content-Type", ""), body.decode("utf-8")

    # AC-HANDOFF-EXPORT-1
    def test_markdown_lists_every_entry_in_window_oldest_first(self) -> None:
        self.add(author="bob", severity="critical", summary="DB failover pending", timestamp="2026-12-14T11:00:00Z")
        self.add(author="alice", severity="warning", summary="Queue is backed up", timestamp="2026-12-14T09:00:00Z")
        self.add(author="alice", severity="info", summary="Docs updated", timestamp="2026-12-14T10:00:00Z")
        self.add(author="carol", severity="info", summary="Outside window", timestamp="2026-12-14T13:00:00Z")

        status, content_type, text = self.markdown(WINDOW)
        self.assertEqual(status, 200)
        self.assertTrue(content_type.startswith("text/markdown"))
        self.assertIn("# Shift briefing", text)
        self.assertIn("Period: 2026-12-14T08:00:00Z to 2026-12-14T12:00:00Z", text)
        self.assertIn("Entries: 3 (critical: 1, warning: 1, info: 1)", text)
        self.assertNotIn("Outside window", text)

        bullets = [line for line in text.splitlines() if line.startswith("- ")]
        self.assertEqual(len(bullets), 3)
        self.assertIn("[WARNING]", bullets[0])
        self.assertIn("Queue is backed up", bullets[0])
        self.assertIn("alice", bullets[0])
        self.assertIn("[INFO]", bullets[1])
        self.assertIn("[CRITICAL]", bullets[2])
        self.assertIn("DB failover pending", bullets[2])

    def test_json_format_has_documented_shape(self) -> None:
        self.add(severity="warning", summary="Check queue", timestamp="2026-12-14T09:00:00Z")
        status, body = self.get_json("/briefing?format=json&" + WINDOW)
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "Shift briefing")
        self.assertEqual(
            body["period"],
            {"since": "2026-12-14T08:00:00Z", "until": "2026-12-14T12:00:00Z"},
        )
        self.assertEqual(
            body["counts"], {"critical": 0, "warning": 1, "info": 0, "total": 1}
        )
        self.assertEqual(len(body["entries"]), 1)
        self.assertEqual(body["entries"][0]["summary"], "Check queue")

    def test_window_bounds_are_inclusive(self) -> None:
        self.add(summary="start", timestamp="2026-12-14T08:00:00Z")
        self.add(summary="end", timestamp="2026-12-14T12:00:00Z")
        _status, body = self.get_json("/briefing?format=json&" + WINDOW)
        self.assertEqual([e["summary"] for e in body["entries"]], ["start", "end"])

    def test_multiline_summary_is_collapsed_to_one_bullet(self) -> None:
        self.add(summary="line one\n\n# not a heading\nline three", timestamp="2026-12-14T09:00:00Z")
        _status, _type, text = self.markdown(WINDOW)
        bullets = [line for line in text.splitlines() if line.startswith("- ")]
        self.assertEqual(len(bullets), 1)
        self.assertIn("line one # not a heading line three", bullets[0])
        # A summary must not be able to inject extra headings into the briefing.
        headings = [line for line in text.splitlines() if line.startswith("#")]
        self.assertEqual(headings, ["# Shift briefing"])

    def test_default_window_is_last_24_hours(self) -> None:
        now = datetime.now(timezone.utc)
        recent = (now - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
        old = (now - timedelta(hours=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.add(summary="recent", timestamp=recent)
        self.add(summary="old", timestamp=old)
        _status, body = self.get_json("/briefing?format=json")
        self.assertEqual([e["summary"] for e in body["entries"]], ["recent"])

    # AC-HANDOFF-EXPORT-2
    def test_empty_window_returns_empty_briefing_not_error(self) -> None:
        self.add(summary="elsewhere", timestamp="2026-12-20T09:00:00Z")
        status, _type, text = self.markdown(WINDOW)
        self.assertEqual(status, 200)
        self.assertIn("Entries: 0 (critical: 0, warning: 0, info: 0)", text)
        self.assertIn("No handoffs in this period.", text)
        self.assertEqual([l for l in text.splitlines() if l.startswith("- ")], [])

    def test_empty_window_json_structure(self) -> None:
        status, body = self.get_json("/briefing?format=json&" + WINDOW)
        self.assertEqual(status, 200)
        self.assertEqual(body["entries"], [])
        self.assertEqual(body["counts"]["total"], 0)

    def test_invalid_parameters_return_400(self) -> None:
        for query in (
            "since=garbage",
            "until=garbage",
            "since=2026-12-15T00:00:00Z&until=2026-12-14T00:00:00Z",
            "format=pdf",
            "format=",
        ):
            with self.subTest(query=query):
                status, body = self.get_json("/briefing?" + query)
                self.assertEqual(status, 400)
                self.assertEqual(body["error"], "validation_failed")


if __name__ == "__main__":
    unittest.main()
