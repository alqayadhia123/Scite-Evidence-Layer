"""Bounded serialization and untrusted-data isolation for MCP tool results."""
from __future__ import annotations

import hashlib
import json
import logging
import re
import unicodedata
from typing import Any

logger = logging.getLogger(__name__)

_INJECTION_PATTERNS = (
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.I),
    re.compile(r"you\s+are\s+now", re.I),
    re.compile(r"\bsystem\s*:", re.I),
    re.compile(r"<\|im_start\|>", re.I),
    re.compile(r"\x60{3}\s*(system|assistant|tool_use)", re.I),
    re.compile(r"<!--.*?-->", re.I | re.S),
    re.compile(
        r"\b(?:call|invoke|execute|run)\s+(?:the\s+)?"
        r"(?:delete|remove|drop|exfiltrate|export)[\w.-]*",
        re.I,
    ),
)


def _as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)


def detect_prompt_injection(value: Any) -> bool:
    """Heuristically flag common instruction-like or tool-abuse patterns.

    This is a diagnostic signal, not a security proof or a substitute for
    structural isolation and authorization controls.
    """
    text = _as_text(value)
    return any(pattern.search(text) for pattern in _INJECTION_PATTERNS)


def sanitize_untrusted_output(value: Any, max_length: int = 12_000) -> str:
    """Convert a value to bounded text and remove Unicode control characters.

    Newline and tab are retained for readable research excerpts. This helper
    does not make retrieved content trusted; callers must preserve provenance
    and keep it separate from system/developer instructions.
    """
    if max_length < 1:
        raise ValueError("max_length must be at least 1.")
    text = _as_text(value)
    cleaned = "".join(
        character
        for character in text
        if character in {"\n", "\t"} or not unicodedata.category(character).startswith("C")
    )
    return cleaned[:max_length]


def prepare_untrusted_result(raw: Any, max_chars: int = 12_000) -> str:
    """Return a size-bounded, explicitly untrusted representation of a tool result."""
    if max_chars < 256:
        raise ValueError("max_chars must be at least 256.")
    serialized = json.dumps(raw, ensure_ascii=False, sort_keys=True, default=str)
    digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    detected = detect_prompt_injection(serialized)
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
