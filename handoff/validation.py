"""Input validation shared by the handoff endpoints.

Specs: specs/handoff-create.md (REQ-HANDOFF-CREATE-2).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

SEVERITIES = ("info", "warning", "critical")
MAX_AUTHOR_LENGTH = 100
MAX_SUMMARY_LENGTH = 500

TIMESTAMP_FORMAT = "%Y-%m-%dT%H:%M:%S.%fZ"


class InvalidBody(Exception):
    """The request body is not a JSON object."""


class ValidationError(Exception):
    """One or more fields are invalid. ``details`` lists every problem found."""

    def __init__(self, details: list[dict[str, str]]):
        super().__init__("validation failed")
        self.details = details


def issue(field: str, message: str) -> dict[str, str]:
    return {"field": field, "message": message}


def parse_instant(value: Any) -> datetime:
    """Parse an ISO-8601 instant into an aware UTC datetime.

    Values without an offset are treated as UTC. Raises ``ValueError`` with a
    human-readable message when the value cannot be used.
    """
    if not isinstance(value, str) or not value.strip():
        raise ValueError("must be an ISO-8601 timestamp such as 2026-12-14T08:00:00Z")
    try:
        parsed = datetime.fromisoformat(value.strip())
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        raise ValueError(
            "must be an ISO-8601 timestamp such as 2026-12-14T08:00:00Z"
        ) from None


def format_instant(moment: datetime) -> str:
    """Format an aware datetime as the fixed-width UTC string used in storage."""
    return moment.astimezone(timezone.utc).strftime(TIMESTAMP_FORMAT)


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _required_text(payload: dict[str, Any], field: str, max_length: int, problems: list):
    value = payload.get(field)
    if value is None:
        problems.append(issue(field, "is required"))
        return None
    if not isinstance(value, str):
        problems.append(issue(field, "must be a string"))
        return None
    text = value.strip()
    if not text:
        problems.append(issue(field, "must not be blank"))
        return None
    if len(text) > max_length:
        problems.append(issue(field, f"must be at most {max_length} characters"))
        return None
    return text


DEFAULT_LIMIT = 50
MAX_LIMIT = 200


def _single(params: dict[str, list[str]], name: str, problems: list) -> str | None:
    """Return the only value of a query parameter, or None if absent."""
    values = params.get(name)
    if not values:
        return None
    if len(values) > 1:
        problems.append(issue(name, "must be given only once"))
        return None
    return values[0]


def validate_window(
    params: dict[str, list[str]], problems: list
) -> tuple[datetime | None, datetime | None]:
    """Validate the shared ``since`` / ``until`` time window parameters."""
    bounds: dict[str, datetime | None] = {"since": None, "until": None}
    for name in bounds:
        raw = _single(params, name, problems)
        if raw is None:
            continue
        try:
            bounds[name] = parse_instant(raw)
        except ValueError as error:
            problems.append(issue(name, str(error)))
    since, until = bounds["since"], bounds["until"]
    if since is not None and until is not None and since > until:
        problems.append(issue("since", "must not be later than until"))
    return since, until


def validate_list_query(params: dict[str, list[str]]) -> dict[str, Any]:
    """Validate ``GET /handoffs`` query parameters (specs/handoff-list.md).

    ``params`` is the mapping produced by ``urllib.parse.parse_qs`` with
    ``keep_blank_values=True``. Raises ``ValidationError`` listing every problem.
    """
    problems: list[dict[str, str]] = []
    since, until = validate_window(params, problems)

    severity = _single(params, "severity", problems)
    if severity is not None and severity not in SEVERITIES:
        problems.append(issue("severity", "must be one of: " + ", ".join(SEVERITIES)))
        severity = None

    limit = DEFAULT_LIMIT
    raw_limit = _single(params, "limit", problems)
    if raw_limit is not None:
        if not raw_limit.isascii() or not raw_limit.isdigit() or not (
            1 <= int(raw_limit) <= MAX_LIMIT
        ):
            problems.append(issue("limit", f"must be an integer from 1 to {MAX_LIMIT}"))
        else:
            limit = int(raw_limit)

    if problems:
        raise ValidationError(problems)

    return {
        "since": format_instant(since) if since else None,
        "until": format_instant(until) if until else None,
        "severity": severity,
        "limit": limit,
    }


BRIEFING_FORMATS = ("markdown", "json")
DEFAULT_BRIEFING_HOURS = 24


def validate_briefing_query(params: dict[str, list[str]]) -> dict[str, Any]:
    """Validate ``GET /briefing`` parameters (specs/handoff-export.md).

    Returns aware UTC ``since`` / ``until`` datetimes (defaults applied) and the
    chosen ``format``. Raises ``ValidationError`` listing every problem.
    """
    problems: list[dict[str, str]] = []
    since, until = validate_window(params, problems)

    fmt = _single(params, "format", problems)
    if fmt is None:
        fmt = "markdown"
    elif fmt not in BRIEFING_FORMATS:
        problems.append(issue("format", "must be one of: " + ", ".join(BRIEFING_FORMATS)))

    if not problems:
        until = until or now_utc()
        since = since or until - timedelta(hours=DEFAULT_BRIEFING_HOURS)
        if since > until:
            problems.append(issue("since", "must not be later than until"))

    if problems:
        raise ValidationError(problems)

    return {"since": since, "until": until, "format": fmt}


def validate_create(payload: Any) -> dict[str, str]:
    """Validate a create payload and return clean values ready for storage.

    Raises ``InvalidBody`` when the payload is not an object and
    ``ValidationError`` listing every invalid field otherwise.
    """
    if not isinstance(payload, dict):
        raise InvalidBody()

    problems: list[dict[str, str]] = []
    author = _required_text(payload, "author", MAX_AUTHOR_LENGTH, problems)
    summary = _required_text(payload, "summary", MAX_SUMMARY_LENGTH, problems)

    severity = payload.get("severity")
    if severity is None:
        problems.append(issue("severity", "is required"))
        severity = None
    elif not isinstance(severity, str) or severity not in SEVERITIES:
        problems.append(
            issue("severity", "must be one of: " + ", ".join(SEVERITIES))
        )
        severity = None

    moment = now_utc()
    if payload.get("timestamp") is not None:
        try:
            moment = parse_instant(payload["timestamp"])
        except ValueError as error:
            problems.append(issue("timestamp", str(error)))

    if problems:
        raise ValidationError(problems)

    return {
        "author": author,
        "severity": severity,
        "summary": summary,
        "timestamp": format_instant(moment),
    }
