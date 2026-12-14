# Spec: Export shift briefing

## Status

approved — acceptance criteria taken from the event guide (Task 3); reviewed by the participant before implementation.

## Intent

Before starting a shift, a teammate exports a short briefing of everything that
was handed off in a time window, as markdown for reading or JSON for tools.

## Requirements

- REQ-HANDOFF-EXPORT-1 — Briefing export: produce a briefing document for a
  time window listing title, period, severity counts, and one line per entry
  with severity and summary.

## Interface

`GET /briefing` with optional query parameters:

| Parameter | Rules |
|-----------|-------|
| `since` | ISO-8601 instant, inclusive; default is 24 hours before `until` |
| `until` | ISO-8601 instant, inclusive; default is the current UTC time |
| `format` | `markdown` (default) or `json` |

Values without a UTC offset are treated as UTC. `since` must not be later than
`until`. Invalid parameters return HTTP 400 with the same error body as
`specs/handoff-list.md`.

Entries are listed oldest first (chronological), so the briefing reads like a log.

Markdown (`Content-Type: text/markdown; charset=utf-8`):

```
# Shift briefing

Period: <since> to <until>
Entries: <n> (critical: <c>, warning: <w>, info: <i>)

- [CRITICAL] <timestamp> — <author>: <summary>
```

Summaries are collapsed to a single line. An empty window renders the same
header with `Entries: 0 (...)` and the line `No handoffs in this period.`.

JSON: `{"title", "period": {"since", "until"}, "counts": {"critical", "warning", "info", "total"}, "entries": [entry, ...]}`.

## Acceptance criteria

- AC-HANDOFF-EXPORT-1 — For a valid window the export includes every handoff
  in that window, oldest first, each with its severity and summary.
- AC-HANDOFF-EXPORT-2 — A window with no handoffs returns HTTP 200 with an empty
  briefing structure (zero entries), not an error.

## Out of scope

- Delivery channels (email, chat), templates, or per-author filtering.

## Open questions

- None.

## Amendments

- None.
