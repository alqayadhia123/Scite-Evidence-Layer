"""Append-only JSONL audit log with a verifiable SHA-256 hash chain.

The log is tamper-evident, not tamper-proof: protect and back up the file.
Do not store credentials, sensitive personal data, or copyrighted full text.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

GENESIS = "0" * 64
_SECRET_KEYS = re.compile(r"(token|secret|password|authorization|api[_-]?key)", re.I)


def _redact(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: ("[REDACTED]" if _SECRET_KEYS.search(str(key)) else _redact(item))
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact(item) for item in value]
    if isinstance(value, tuple):
        return [_redact(item) for item in value]
    return value


def _canonical(data: dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


class AuditLog:
    """Writes chained audit events and verifies sequence/hash integrity."""

    def __init__(self, path: str | Path = "artifacts/audit.jsonl") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, event: str, payload: dict[str, Any]) -> dict[str, Any]:
        previous = GENESIS
        if self.path.exists() and self.path.stat().st_size:
            previous = self._last_hash()
        body = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "event": event,
            "payload": _redact(payload),
            "previous_hash": previous,
        }
        digest = hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()
        entry = {**body, "event_hash": digest}
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(_canonical(entry) + "\n")
        return entry

    def _last_hash(self) -> str:
        last = ""
        with self.path.open("r", encoding="utf-8") as stream:
            for line in stream:
                if line.strip():
                    last = line
        if not last:
            return GENESIS
        return json.loads(last)["event_hash"]

    def verify(self) -> dict[str, Any]:
        previous = GENESIS
        count = 0
        if not self.path.exists():
            return {"valid": True, "events": 0, "reason": "audit file does not exist"}
        with self.path.open("r", encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, start=1):
                if not line.strip():
                    continue
                entry = json.loads(line)
                claimed = entry.pop("event_hash", None)
                if entry.get("previous_hash") != previous:
                    return {"valid": False, "events": count, "line": line_number,
                            "reason": "previous_hash mismatch"}
                actual = hashlib.sha256(_canonical(entry).encode("utf-8")).hexdigest()
                if claimed != actual:
                    return {"valid": False, "events": count, "line": line_number,
                            "reason": "event_hash mismatch"}
                previous = claimed
                count += 1
        return {"valid": True, "events": count, "head": previous}
