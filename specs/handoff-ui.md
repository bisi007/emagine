# Spec: Minimal UI

## Status

approved — acceptance criteria taken from the event guide (Task 4, stretch); reviewed by the participant before implementation.

## Intent

A single static page served by the same service lets a teammate create a
handoff and see the recent entries without using curl.

## Requirements

- REQ-HANDOFF-UI-1 — Minimal UI: one page with a create form and a table of
  recent handoffs, using only the HTTP API defined in the other specs.

## Interface

`GET /` returns an HTML page. The page:

- has a form with the same fields as `specs/handoff-create.md` (author,
  severity, summary) and posts to `POST /handoffs`;
- shows server validation errors next to the form;
- renders a table loaded from `GET /handoffs`, refreshed after each successful
  submission;
- renders all user text with `textContent`, never as HTML.

## Acceptance criteria

- AC-HANDOFF-UI-1 — A user can submit author, severity, and summary through the
  UI and the entry is created through `POST /handoffs`.
- AC-HANDOFF-UI-2 — The list view shows the data returned by `GET /handoffs`,
  including entries created through the UI.

## Out of scope

- Filters, export, authentication, or any front-end framework.

## Open questions

- None.

## Amendments

- None.
