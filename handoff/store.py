"""SQLite storage for handoff entries.

Specs: specs/handoff-create.md (REQ-HANDOFF-CREATE-1).
"""

from __future__ import annotations

import sqlite3
from contextlib import closing
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS handoffs (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    author    TEXT NOT NULL,
    severity  TEXT NOT NULL CHECK (severity IN ('info', 'warning', 'critical')),
    summary   TEXT NOT NULL,
    timestamp TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_handoffs_timestamp ON handoffs (timestamp, id);
"""


def _row_to_entry(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "author": row["author"],
        "severity": row["severity"],
        "summary": row["summary"],
        "timestamp": row["timestamp"],
    }


class HandoffStore:
    """A file-backed store. Each call opens its own short-lived connection."""

    def __init__(self, path: str):
        self.path = path
        with closing(self._connect()) as connection:
            connection.executescript(SCHEMA)
            connection.commit()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=5)
        connection.row_factory = sqlite3.Row
        return connection

    def create(self, entry: dict[str, str]) -> dict[str, Any]:
        """Insert one validated entry atomically and return it with its id."""
        with closing(self._connect()) as connection:
            with connection:  # commit on success, roll back on error
                cursor = connection.execute(
                    "INSERT INTO handoffs (author, severity, summary, timestamp) "
                    "VALUES (?, ?, ?, ?)",
                    (
                        entry["author"],
                        entry["severity"],
                        entry["summary"],
                        entry["timestamp"],
                    ),
                )
                row = connection.execute(
                    "SELECT * FROM handoffs WHERE id = ?", (cursor.lastrowid,)
                ).fetchone()
        return _row_to_entry(row)

    def find(
        self,
        *,
        since: str | None = None,
        until: str | None = None,
        severity: str | None = None,
        limit: int = 50,
        oldest_first: bool = False,
    ) -> list[dict[str, Any]]:
        """Return entries in the inclusive [since, until] window.

        Newest first by default (timestamp, then id); ``oldest_first`` reverses
        the order. ``limit`` is always applied; pass ``-1`` for no limit.
        """
        clauses: list[str] = []
        args: list[Any] = []
        if since is not None:
            clauses.append("timestamp >= ?")
            args.append(since)
        if until is not None:
            clauses.append("timestamp <= ?")
            args.append(until)
        if severity is not None:
            clauses.append("severity = ?")
            args.append(severity)
        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        direction = "ASC" if oldest_first else "DESC"
        sql = (
            f"SELECT * FROM handoffs {where} "
            f"ORDER BY timestamp {direction}, id {direction} LIMIT ?"
        )
        args.append(limit)
        with closing(self._connect()) as connection:
            rows = connection.execute(sql, args).fetchall()
        return [_row_to_entry(row) for row in rows]

    def count(self) -> int:
        with closing(self._connect()) as connection:
            return connection.execute("SELECT COUNT(*) FROM handoffs").fetchone()[0]
