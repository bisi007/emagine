"""Shift briefing export.

Specs: specs/handoff-export.md (REQ-HANDOFF-EXPORT-1).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from .validation import SEVERITIES

DISPLAY_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
TITLE = "Shift briefing"
EMPTY_MESSAGE = "No handoffs in this period."


def _display(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime(DISPLAY_FORMAT)


def build_briefing(
    entries: list[dict[str, Any]], since: datetime, until: datetime
) -> dict[str, Any]:
    """Build the briefing structure; ``entries`` must already be oldest first."""
    counts = {severity: 0 for severity in reversed(SEVERITIES)}  # critical first
    for entry in entries:
        counts[entry["severity"]] += 1
    counts["total"] = len(entries)
    return {
        "title": TITLE,
        "period": {"since": _display(since), "until": _display(until)},
        "counts": counts,
        "entries": entries,
    }


def _one_line(text: str) -> str:
    return " ".join(text.split())


def render_markdown(briefing: dict[str, Any]) -> str:
    counts = briefing["counts"]
    lines = [
        f"# {briefing['title']}",
        "",
        f"Period: {briefing['period']['since']} to {briefing['period']['until']}",
        (
            f"Entries: {counts['total']} (critical: {counts['critical']}, "
            f"warning: {counts['warning']}, info: {counts['info']})"
        ),
        "",
    ]
    if not briefing["entries"]:
        lines.append(EMPTY_MESSAGE)
    for entry in briefing["entries"]:
        lines.append(
            f"- [{entry['severity'].upper()}] {entry['timestamp']} — "
            f"{_one_line(entry['author'])}: {_one_line(entry['summary'])}"
        )
    return "\n".join(lines) + "\n"
