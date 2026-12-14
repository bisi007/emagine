# Demo

## Purpose

Show the Shift Handoff Log end to end on one machine: a teammate records an
end-of-shift note, the next teammate lists and filters notes, and exports a
short briefing. The stretch UI covers the same create and list flow in a browser.

## Approved acceptance criteria to demonstrate

All ids below come from approved specs in `specs/`. They are the ones planned
for the live demo; each is also covered by an automated test in `tests/`.

- AC-HANDOFF-CREATE-1 — a valid handoff is stored and returns an id
- AC-HANDOFF-LIST-1 — default list, newest first
- AC-HANDOFF-LIST-2 — filter by severity
- AC-HANDOFF-EXPORT-1 — briefing for a time window
- AC-HANDOFF-UI-1 — create a handoff through the web page
- AC-HANDOFF-UI-2 — the page lists entries from the API

## Demo notes

Prerequisites: Python 3.11+, no other installs. Use a throwaway database so the
demo starts empty.

1. Setup: `HANDOFF_DB=demo.db python3 -m handoff` (PowerShell:
   `$env:HANDOFF_DB="demo.db"; python -m handoff`). Open http://127.0.0.1:8080/.
2. Create: in the page, save a `warning` handoff with a realistic summary
   (AC-HANDOFF-CREATE-1, AC-HANDOFF-UI-1). Add one `info` and one `critical`.
3. List: the table shows all three, newest first (AC-HANDOFF-LIST-1,
   AC-HANDOFF-UI-2). Then open `/handoffs?severity=warning` to show the filter
   (AC-HANDOFF-LIST-2).
4. Export: open `/briefing` for the last 24 hours (AC-HANDOFF-EXPORT-1).
5. Traceability: show a merged pull request with its AC checklist and the
   `Spec:` trailers on its commits.

If a step fails live, say which acceptance criterion is blocked and do not
claim it.
