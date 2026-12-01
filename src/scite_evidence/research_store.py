"""Normalized SQLite research event store complementing the hash-chain audit."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


class ResearchStore:
    """Queryable research events for screening and PRISMA-style accounting.

    Counts are descriptive workflow records. This store does not by itself make
    a review PRISMA 2020 compliant; search coverage and deduplication must be
    documented by the review protocol.
    """

    def __init__(self, db_path: str | Path = "artifacts/research.sqlite3") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.db_path, timeout=30)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._connect() as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS searches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp_utc TEXT NOT NULL,
                    query TEXT NOT NULL,
                    source TEXT NOT NULL,
                    records_identified INTEGER NOT NULL DEFAULT 0,
                    metadata_json TEXT NOT NULL DEFAULT '{}'
                );
                CREATE TABLE IF NOT EXISTS screenings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp_utc TEXT NOT NULL,
                    identifier TEXT NOT NULL,
                    decision TEXT NOT NULL CHECK(decision IN ('included','excluded','pending')),
                    stage TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    reviewer TEXT NOT NULL,
                    evidence_pointer TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_screenings_identifier
                    ON screenings(identifier);
                CREATE INDEX IF NOT EXISTS idx_screenings_stage_decision
                    ON screenings(stage, decision);
                CREATE TABLE IF NOT EXISTS tool_calls (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp_utc TEXT NOT NULL,
                    tool_name TEXT NOT NULL,
                    is_error INTEGER NOT NULL,
                    duration_ms REAL,
                    result_sha256 TEXT,
                    result_characters INTEGER
                );
                CREATE TABLE IF NOT EXISTS agent_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp_utc TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_agent_events_type
                    ON agent_events(event_type);
                """
            )

    def log_search(
        self,
        query: str,
        source: str,
        records_identified: int,
        metadata: dict[str, Any] | None = None,
    ) -> int:
        if records_identified < 0:
            raise ValueError("records_identified cannot be negative.")
        with self._connect() as conn:
            cursor = conn.execute(
                """INSERT INTO searches
                   (timestamp_utc, query, source, records_identified, metadata_json)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    _utc_now(),
                    query,
                    source,
                    records_identified,
                    json.dumps(metadata or {}, ensure_ascii=False, sort_keys=True, default=str),
                ),
            )
            return int(cursor.lastrowid)

    def log_screening(
        self,
        identifier: str,
        decision: str,
        reason: str,
        *,
        stage: str = "title_abstract",
        reviewer: str = "human_or_agent",
        evidence_pointer: str | None = None,
    ) -> int:
        if decision not in {"included", "excluded", "pending"}:
            raise ValueError("decision must be included, excluded, or pending.")
        if not identifier.strip() or not reason.strip() or not stage.strip():
            raise ValueError("identifier, reason, and stage must be non-empty.")
        with self._connect() as conn:
            cursor = conn.execute(
                """INSERT INTO screenings
                   (timestamp_utc, identifier, decision, stage, reason, reviewer, evidence_pointer)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (_utc_now(), identifier, decision, stage, reason, reviewer, evidence_pointer),
            )
            return int(cursor.lastrowid)

    def log_tool_call(
        self,
        tool_name: str,
        result: Any,
        *,
        is_error: bool = False,
        duration_ms: float | None = None,
    ) -> int:
        serialized = json.dumps(result, ensure_ascii=False, sort_keys=True, default=str)
        with self._connect() as conn:
            cursor = conn.execute(
                """INSERT INTO tool_calls
                   (timestamp_utc, tool_name, is_error, duration_ms,
                    result_sha256, result_characters)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    _utc_now(),
                    tool_name,
                    int(is_error),
                    duration_ms,
                    hashlib.sha256(serialized.encode("utf-8")).hexdigest(),
                    len(serialized),
                ),
            )
            return int(cursor.lastrowid)

    def log_agent_event(self, event_type: str, payload: dict[str, Any]) -> int:
        """Persist a bounded, secret-redacted orchestration event with a payload digest."""
        if not event_type.strip():
            raise ValueError("event_type must be non-empty.")
        safe_payload = {
            key: ("[REDACTED]" if any(
                marker in key.lower()
                for marker in ("token", "secret", "password", "authorization", "api_key")
            ) else value)
            for key, value in payload.items()
        }
        serialized = json.dumps(
            safe_payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
        )
        with self._connect() as conn:
            cursor = conn.execute(
                """INSERT INTO agent_events
                   (timestamp_utc, event_type, payload_json, payload_sha256)
                   VALUES (?, ?, ?, ?)""",
                (
                    _utc_now(),
                    event_type,
                    serialized,
                    hashlib.sha256(serialized.encode("utf-8")).hexdigest(),
                ),
            )
            return int(cursor.lastrowid)

    def search_agent_events(self, event_type: str) -> list[dict[str, Any]]:
        """Return orchestration events of one exact event type in insertion order."""
        with self._connect() as conn:
            rows = conn.execute(
                """SELECT id, timestamp_utc, event_type, payload_json, payload_sha256
                   FROM agent_events WHERE event_type = ? ORDER BY id""",
                (event_type,),
            ).fetchall()
        return [
            {
                "id": row["id"],
                "timestamp_utc": row["timestamp_utc"],
                "event_type": row["event_type"],
                "payload": json.loads(row["payload_json"]),
                "payload_sha256": row["payload_sha256"],
            }
            for row in rows
        ]

    def prisma_summary(self) -> dict[str, Any]:
        with self._connect() as conn:
            identified = conn.execute(
                "SELECT COALESCE(SUM(records_identified), 0) FROM searches"
            ).fetchone()[0]
            total_screenings = conn.execute("SELECT COUNT(*) FROM screenings").fetchone()[0]
            rows = conn.execute(
                """SELECT stage, decision, COUNT(*) AS count
                   FROM screenings GROUP BY stage, decision ORDER BY stage, decision"""
            ).fetchall()
            decisions = {
                row["stage"]: {"included": 0, "excluded": 0, "pending": 0}
                for row in rows
            }
            for row in rows:
                decisions[row["stage"]][row["decision"]] = row["count"]
            tool_calls = conn.execute("SELECT COUNT(*) FROM tool_calls").fetchone()[0]
        return {
            "records_identified_reported_by_searches": identified,
            "screening_decisions_recorded": total_screenings,
            "screening_by_stage": decisions,
            "tool_calls_recorded": tool_calls,
            "reporting_note": (
                "Descriptive counts only; deduplication and PRISMA flow reconciliation "
                "must be recorded separately."
            ),
        }
