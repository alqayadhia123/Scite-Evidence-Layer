"""Bounded serialization and untrusted-data isolation for MCP tool results."""
from __future__ import annotations

import hashlib
import json
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

_INJECTION_PATTERNS = (
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.I),
    re.compile(r"you\s+are\s+now", re.I),
    re.compile(r"\bsystem\s*:", re.I),
    re.compile(r"<\|im_start\|>", re.I),
    re.compile(r"```\s*(system|assistant)", re.I),
)


def prepare_untrusted_result(raw: Any, max_chars: int = 12_000) -> str:
    """Return a size-bounded, explicitly untrusted representation of a tool result."""
    if max_chars < 256:
        raise ValueError("max_chars must be at least 256.")
    serialized = json.dumps(raw, ensure_ascii=False, sort_keys=True, default=str)
    digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    detected = any(pattern.search(serialized) for pattern in _INJECTION_PATTERNS)
    if detected:
        logger.warning("Potential prompt-injection text detected in retrieved tool data.")
    truncated = len(serialized) > max_chars
    envelope = {
        "trust": "untrusted_retrieved_data",
        "truncated": truncated,
        "original_characters": len(serialized),
        "sha256": digest,
        "possible_instruction_like_content": detected,
        "preview": serialized[:max_chars],
    }
    payload = (
        json.dumps(envelope, ensure_ascii=False)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
    )
    return "<untrusted_tool_result>\n" + payload + "\n</untrusted_tool_result>"
