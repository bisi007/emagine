"""Acceptance tests for specs/handoff-ui.md (Task 4).

These check what the server delivers and the contract the page relies on. The
interactive behaviour (submit, render) is verified manually in a browser; see
DEMO.md.
"""

from __future__ import annotations

import re
import unittest

from tests.support import ServiceTestCase


class UiTests(ServiceTestCase):
    def fetch_text(self, path: str):
        status, headers, body = self.request("GET", path)
        return status, headers, body.decode("utf-8")

    def test_index_page_is_served_with_security_headers(self) -> None:
        status, headers, html = self.fetch_text("/")
        self.assertEqual(status, 200)
        self.assertTrue(headers["Content-Type"].startswith("text/html"))
        self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertIn("<title>Shift Handoff Log</title>", html)

    # AC-HANDOFF-UI-1
    def test_form_has_the_same_fields_as_the_create_api(self) -> None:
        _status, _headers, html = self.fetch_text("/")
        self.assertIn('id="handoff-form"', html)
        for field in ("author", "severity", "summary"):
            self.assertRegex(html, rf'name="{field}"')
        for severity in ("info", "warning", "critical"):
            self.assertIn(f'<option value="{severity}">', html)

    def test_script_posts_to_the_create_endpoint(self) -> None:
        _status, headers, js = self.fetch_text("/app.js")
        self.assertTrue(headers["Content-Type"].startswith("text/javascript"))
        self.assertRegex(js, r'fetch\("/handoffs",\s*\{\s*method:\s*"POST"')
        for field in ("author", "severity", "summary"):
            self.assertIn(f"{field}:", js)

    # AC-HANDOFF-UI-2
    def test_script_loads_the_list_from_the_list_endpoint(self) -> None:
        _status, _headers, js = self.fetch_text("/app.js")
        self.assertRegex(js, r'fetch\("/handoffs",\s*\{\s*headers')
        self.assertIn("body.items", js)

    def test_page_data_comes_from_the_api_including_ui_created_entries(self) -> None:
        # What the page would send, then what its list call receives.
        status, created = self.post(
            {"author": "ui-user", "severity": "warning", "summary": "Created from the form"}
        )
        self.assertEqual(status, 201)
        _status, body = self.get_json("/handoffs")
        self.assertEqual([i["id"] for i in body["items"]], [created["id"]])

    def test_user_text_is_never_written_as_html(self) -> None:
        _status, _headers, js = self.fetch_text("/app.js")
        for unsafe in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
            self.assertNotIn(unsafe, js)
        self.assertIn("textContent", js)

    def test_page_has_no_inline_script_or_style(self) -> None:
        _status, _headers, html = self.fetch_text("/")
        self.assertNotRegex(html, r"<script(?![^>]*\bsrc=)[^>]*>")
        self.assertNotIn("<style", html)
        self.assertIsNone(re.search(r"\son\w+=", html))

    def test_unknown_static_path_is_404(self) -> None:
        status, _headers, _body = self.request("GET", "/static/../server.py")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
