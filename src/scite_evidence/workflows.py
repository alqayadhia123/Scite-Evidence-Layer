"""Schema-first Sentinel, Synthesizer, and Auditor workflow primitives."""
from __future__ import annotations

import time
from typing import Any

from .audit import AuditLog
from .client import SciteMCPClient
from .records import ScreeningDecision, ScreeningRecord
from .research_store import ResearchStore


class EvidenceWorkflow:
    def __init__(
        self,
        client: SciteMCPClient,
        audit: AuditLog | None = None,
        research_store: ResearchStore | None = None,
    ) -> None:
        self.client = client
        self.audit = audit or AuditLog(client.settings.audit_path)
        self.research_store = research_store

    async def discover_tools(self) -> list[dict[str, Any]]:
        tools = await self.client.list_tools()
        self.audit.append(
            "mcp_tools_discovered",
            {
                "tool_names": [tool["name"] for tool in tools],
                "schemas": {tool["name"]: tool["inputSchema"] for tool in tools},
            },
        )
        return tools

    async def invoke(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        started = time.perf_counter()
        result = await self.client.call_tool(tool_name, arguments, validate_schema=True)
        elapsed_ms = (time.perf_counter() - started) * 1000
        is_error = bool(result.get("isError", False))
        self.audit.append(
            "mcp_tool_invoked",
            {"tool_name": tool_name, "arguments": arguments, "is_error": is_error},
        )
        if self.research_store is not None:
            self.research_store.log_tool_call(
                tool_name, result, is_error=is_error, duration_ms=elapsed_ms
            )
        return result

    def record_search(
        self,
        query: str,
        source: str,
        records_identified: int,
        metadata: dict[str, Any] | None = None,
    ) -> int | None:
        if self.research_store is None:
            return None
        search_id = self.research_store.log_search(query, source, records_identified, metadata)
        self.audit.append(
            "research_search_recorded",
            {
                "search_id": search_id,
                "query": query,
                "source": source,
                "records_identified": records_identified,
            },
        )
        return search_id

    def record_screening(
        self,
        identifier: str,
        decision: ScreeningDecision | str,
        reason: str,
        *,
        stage: str = "title_abstract",
        reviewer: str = "human_or_agent",
        evidence_pointer: str | None = None,
    ) -> ScreeningRecord:
        decision = ScreeningDecision(decision)
        if not reason.strip():
            raise ValueError("A non-empty reason is required for every screening decision.")
        record = ScreeningRecord(
            identifier=identifier,
            decision=decision,
            reason=reason,
            stage=stage,
            reviewer=reviewer,
            evidence_pointer=evidence_pointer,
        )
        self.audit.append("screening_decision", record.to_dict())
        if self.research_store is not None:
            self.research_store.log_screening(
                identifier,
                decision.value,
                reason,
                stage=stage,
                reviewer=reviewer,
                evidence_pointer=evidence_pointer,
            )
        return record

    def research_summary(self) -> dict[str, Any] | None:
        if self.research_store is None:
            return None
        return self.research_store.prisma_summary()

    def audit_integrity(self) -> dict[str, Any]:
        return self.audit.verify()
