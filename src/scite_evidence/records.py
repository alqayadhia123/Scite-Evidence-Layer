"""Explicit epistemic states for research records and screening."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import StrEnum
from typing import Any


class CitationContext(StrEnum):
    SUPPORTING = "supporting"
    CONTRASTING = "contrasting"
    MENTIONING = "mentioning"
    MIXED = "mixed"
    UNKNOWN = "unknown"


class EditorialStatus(StrEnum):
    RETRACTED = "retracted"
    CORRECTED = "corrected"
    EXPRESSION_OF_CONCERN = "expression_of_concern"
    NONE_REPORTED = "none_reported"
    UNKNOWN = "unknown"


class ScreeningDecision(StrEnum):
    INCLUDED = "included"
    EXCLUDED = "excluded"
    PENDING = "pending"


@dataclass(slots=True)
class EvidenceRecord:
    identifier: str
    title: str | None = None
    citation_context: CitationContext = CitationContext.UNKNOWN
    editorial_status: EditorialStatus = EditorialStatus.UNKNOWN
    full_text_access: str = "unknown"
    full_text_read: bool = False
    study_design: str | None = None
    population: str | None = None
    limitations: list[str] = field(default_factory=list)
    source_tool: str | None = None
    source_query: str | None = None
    notes: str = ""
    raw_metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["citation_context"] = self.citation_context.value
        data["editorial_status"] = self.editorial_status.value
        return data


@dataclass(slots=True)
class ScreeningRecord:
    identifier: str
    decision: ScreeningDecision
    reason: str
    stage: str = "title_abstract"
    reviewer: str = "human_or_agent"
    evidence_pointer: str | None = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["decision"] = self.decision.value
        return data
