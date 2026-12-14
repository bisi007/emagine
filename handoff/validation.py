"""Input validation shared by the handoff endpoints.

Specs: specs/handoff-create.md (REQ-HANDOFF-CREATE-2).
"""

from __future__ import annotations

from datetime import datetime, timezone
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
