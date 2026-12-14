# Spec: Create handoff entry

## Status

approved — acceptance criteria taken from the event guide (Task 1); reviewed by the participant before implementation.

## Intent

A teammate ending a shift or focus block records a handoff entry so the next
person can see what happened. An entry has an author id, a UTC timestamp, a
severity (`info`, `warning`, `critical`), and a short summary. The entry is
persisted and a stable id is returned.

## Requirements

- REQ-HANDOFF-CREATE-1 — Store handoff record: a valid entry is persisted in
  SQLite and survives a service restart; the response contains a stable id.
- REQ-HANDOFF-CREATE-2 — Validate input: invalid or incomplete input is
  rejected with a client error (HTTP 400) and nothing is stored.

## Interface

`POST /handoffs` with a JSON object body:

| Field | Required | Rules |
|-------|----------|-------|
| `author` | yes | non-empty string after trimming, at most 100 characters |
| `severity` | yes | one of `info`, `warning`, `critical` (exact, lowercase) |
| `summary` | yes | non-empty string after trimming, at most 500 characters |
| `timestamp` | no | ISO-8601 instant; values without an offset are treated as UTC; defaults to the server's current UTC time |

Success: HTTP 201 with the stored entry
`{"id", "author", "severity", "summary", "timestamp"}` where `timestamp` is
normalised to UTC (`YYYY-MM-DDTHH:MM:SS.ffffffZ`).

Failure: HTTP 400 with `{"error": "validation_failed", "details": [{"field", "message"}, ...]}`
(or `{"error": "invalid_json"}` when the body is not a JSON object).

## Acceptance criteria

- AC-HANDOFF-CREATE-1 — A valid payload is stored and the response returns a
  stable id; the entry is still present after the service is restarted.
- AC-HANDOFF-CREATE-2 — A payload with a missing or blank required field
  (`author`, `severity`, `summary`), or a summary that is too long, returns HTTP
  400 with a clear message and stores no row.
- AC-HANDOFF-CREATE-3 — A severity outside `info` / `warning` / `critical` is
  rejected with HTTP 400 and stores no row.

## Out of scope

- Authentication, editing, or deleting entries.
- Listing, filtering, and export (see `specs/handoff-list.md` and
  `specs/handoff-export.md`).

## Open questions

- None.

## Amendments

- None.
