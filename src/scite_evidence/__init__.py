"""Scite Evidence Layer: auditable workflows over Scite MCP."""

__version__ = "0.2.0"

from .agent import SciteResearchAgent
from .audit import AuditLog
from .client import SciteMCPClient
from .research_store import ResearchStore
from .security import prepare_untrusted_result
from .workflows import EvidenceWorkflow

__all__ = [
    "AuditLog",
    "EvidenceWorkflow",
    "ResearchStore",
    "SciteMCPClient",
    "SciteResearchAgent",
    "prepare_untrusted_result",
]
