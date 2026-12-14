# Implementation plan

## Summary

Build the Shift Handoff Log as a small local HTTP service: Client -> HTTP API
-> SQLite file. The service uses only the Python 3 standard library
(`http.server`, `sqlite3`, `json`, `datetime`), so it runs on one machine with no
install step and no secrets. Work is delivered as one task per feature branch,
each driven by its approved spec, registered with the hackathon MCP server
before implementation, and merged to `main` after its tests pass.

```
Client (curl / browser)  ->  HTTP API (handoff/server.py)  ->  SQLite (handoff.db)
```

## Plan items

- Task 1, create entry: `POST /handoffs`, validation, SQLite storage
  (REQ-HANDOFF-CREATE-1, REQ-HANDOFF-CREATE-2).
- Task 1, verification: unit and HTTP tests for valid create, missing fields,
  bad severity, restart persistence (AC-HANDOFF-CREATE-1, AC-HANDOFF-CREATE-2,
  AC-HANDOFF-CREATE-3).
- Task 2, list and filter: `GET /handoffs` with `since`, `until`, `severity`,
  `limit` (REQ-HANDOFF-LIST-1).
- Task 2, verification: tests for default limit and order, severity filter,
  invalid parameters (AC-HANDOFF-LIST-1, AC-HANDOFF-LIST-2, AC-HANDOFF-LIST-3).
- Task 3, export: `GET /briefing` in markdown or JSON (REQ-HANDOFF-EXPORT-1).
- Task 3, verification: tests for window content, ordering, empty window
  (AC-HANDOFF-EXPORT-1, AC-HANDOFF-EXPORT-2).
- Task 4 (stretch), UI: static page served at `/` (REQ-HANDOFF-UI-1).
- Task 4, verification: page serving test and manual browser check
  (AC-HANDOFF-UI-1, AC-HANDOFF-UI-2).
- Deployment notes: how to run locally in `DEPLOY.md`; demo script in `DEMO.md`.

## Traceability

| Plan item | REQ ids | Spec |
|-----------|---------|------|
| Task 1 | REQ-HANDOFF-CREATE-1, REQ-HANDOFF-CREATE-2 | `specs/handoff-create.md` |
| Task 2 | REQ-HANDOFF-LIST-1 | `specs/handoff-list.md` |
| Task 3 | REQ-HANDOFF-EXPORT-1 | `specs/handoff-export.md` |
| Task 4 | REQ-HANDOFF-UI-1 | `specs/handoff-ui.md` |
