# Spec: List and filter handoffs

## Status

approved — acceptance criteria taken from the event guide (Task 2); reviewed by the participant before implementation.

## Intent

The next teammate lists recent handoff entries, newest first, and narrows them
by time range and severity.

## Requirements

- REQ-HANDOFF-LIST-1 — Query handoffs: entries can be listed newest-first with
  optional `since`, `until`, and `severity` filters and a bounded page size.

## Interface

`GET /handoffs` with optional query parameters:

| Parameter | Rules |
|-----------|-------|
| `since` | ISO-8601 instant, inclusive lower bound on the entry timestamp |
| `until` | ISO-8601 instant, inclusive upper bound on the entry timestamp |
| `severity` | one of `info`, `warning`, `critical` |
| `limit` | integer from 1 to 200; default 50 |

Values without a UTC offset are treated as UTC. `since` must not be later than
`until`.

Success: HTTP 200 with `{"items": [entry, ...], "limit": <limit used>}`, ordered
by timestamp descending (ties broken by id descending). Each entry has the same
shape as in `specs/handoff-create.md`.

Failure: HTTP 400 with `{"error": "validation_failed", "details": [{"field", "message"}, ...]}`.

## Acceptance criteria

- AC-HANDOFF-LIST-1 — With no parameters the list returns the most recent
  entries, newest first, up to the documented default limit of 50.
- AC-HANDOFF-LIST-2 — Filtering by `severity` returns only entries with that
  severity.
- AC-HANDOFF-LIST-3 — An unparseable `since` or `until`, a `since` later than
  `until`, an invalid `severity`, or an invalid `limit` returns HTTP 400 with a
  clear message and never HTTP 500.

## Out of scope

- Pagination cursors, full-text search, sorting options other than newest-first.

## Open questions

- None.

## Amendments

- None.
