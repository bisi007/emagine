"""Acceptance tests for specs/handoff-list.md (Task 2)."""

from __future__ import annotations

import unittest

from tests.support import ServiceTestCase


class ListHandoffTests(ServiceTestCase):
    # AC-HANDOFF-LIST-1
    def test_default_list_is_newest_first(self) -> None:
        self.add(summary="first", timestamp="2026-12-14T08:00:00Z")
        self.add(summary="third", timestamp="2026-12-14T10:00:00Z")
        self.add(summary="second", timestamp="2026-12-14T09:00:00Z")

        status, body = self.get_json("/handoffs")
        self.assertEqual(status, 200)
        self.assertEqual([i["summary"] for i in body["items"]], ["third", "second", "first"])
        self.assertEqual(body["limit"], 50)

    def test_equal_timestamps_break_ties_by_newest_id(self) -> None:
        a = self.add(summary="a", timestamp="2026-12-14T08:00:00Z")
        b = self.add(summary="b", timestamp="2026-12-14T08:00:00Z")
        _status, body = self.get_json("/handoffs")
        self.assertEqual([i["id"] for i in body["items"]], [b["id"], a["id"]])

    def test_default_limit_is_50(self) -> None:
        for n in range(55):
            self.add(summary=f"n{n}", timestamp=f"2026-12-14T08:{n:02d}:00Z")
        _status, body = self.get_json("/handoffs")
        self.assertEqual(len(body["items"]), 50)
        self.assertEqual(body["items"][0]["summary"], "n54")

    def test_explicit_limit(self) -> None:
        for n in range(5):
            self.add(summary=f"n{n}", timestamp=f"2026-12-14T08:0{n}:00Z")
        _status, body = self.get_json("/handoffs?limit=2")
        self.assertEqual([i["summary"] for i in body["items"]], ["n4", "n3"])
        self.assertEqual(body["limit"], 2)

    def test_empty_store_returns_empty_list(self) -> None:
        status, body = self.get_json("/handoffs")
        self.assertEqual(status, 200)
        self.assertEqual(body["items"], [])

    def test_time_window_is_inclusive(self) -> None:
        self.add(summary="before", timestamp="2026-12-14T07:59:59Z")
        self.add(summary="start", timestamp="2026-12-14T08:00:00Z")
        self.add(summary="end", timestamp="2026-12-14T09:00:00Z")
        self.add(summary="after", timestamp="2026-12-14T09:00:01Z")
        _status, body = self.get_json(
            "/handoffs?since=2026-12-14T08:00:00Z&until=2026-12-14T09:00:00Z"
        )
        self.assertEqual([i["summary"] for i in body["items"]], ["end", "start"])

    def test_offset_timestamps_are_normalised_to_utc(self) -> None:
        self.add(summary="in", timestamp="2026-12-14T08:00:00Z")
        # 13:30+05:30 is 08:00 UTC; the '+' must be URL-encoded as %2B.
        _status, body = self.get_json("/handoffs?since=2026-12-14T13:30:00%2B05:30")
        self.assertEqual([i["summary"] for i in body["items"]], ["in"])

    # AC-HANDOFF-LIST-2
    def test_severity_filter_returns_only_matching_rows(self) -> None:
        self.add(severity="info", summary="i")
        self.add(severity="warning", summary="w1")
        self.add(severity="warning", summary="w2")
        self.add(severity="critical", summary="c")
        status, body = self.get_json("/handoffs?severity=warning")
        self.assertEqual(status, 200)
        self.assertEqual({i["severity"] for i in body["items"]}, {"warning"})
        self.assertEqual(len(body["items"]), 2)

    def test_severity_and_window_combine(self) -> None:
        self.add(severity="warning", summary="old", timestamp="2026-12-13T08:00:00Z")
        self.add(severity="warning", summary="new", timestamp="2026-12-14T08:00:00Z")
        self.add(severity="info", summary="other", timestamp="2026-12-14T08:00:00Z")
        _status, body = self.get_json(
            "/handoffs?severity=warning&since=2026-12-14T00:00:00Z"
        )
        self.assertEqual([i["summary"] for i in body["items"]], ["new"])

    # AC-HANDOFF-LIST-3
    def test_invalid_parameters_return_400_not_500(self) -> None:
        cases = [
            "since=yesterday",
            "until=not-a-date",
            "since=",
            "since=2026-12-15T00:00:00Z&until=2026-12-14T00:00:00Z",
            "severity=urgent",
            "severity=",
            "limit=0",
            "limit=201",
            "limit=abc",
            "limit=-1",
            "since=2026-12-14T00:00:00Z&since=2026-12-13T00:00:00Z",
        ]
        for query in cases:
            with self.subTest(query=query):
                status, body = self.get_json("/handoffs?" + query)
                self.assertEqual(status, 400, body)
                self.assertEqual(body["error"], "validation_failed")
                self.assertTrue(body["details"])
                self.assertTrue(all(d["field"] and d["message"] for d in body["details"]))

    def test_all_problems_are_reported_together(self) -> None:
        _status, body = self.get_json("/handoffs?since=x&severity=y&limit=z")
        self.assertEqual({d["field"] for d in body["details"]}, {"since", "severity", "limit"})


if __name__ == "__main__":
    unittest.main()
