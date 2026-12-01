"""Schema-first Sentinel, Synthesizer, and Auditor workflow primitives."""
from __future__ import annotations

from typing import Any

from .audit import AuditLog
from .client import SciteMCPClient
from .records import ScreeningDecision, ScreeningRecord


class EvidenceWorkflow:
    def __init__(self, client: SciteMCPClient, audit: AuditLog | None = None) -> None:
        self.client = client
        self.audit = audit or AuditLog()

    async def discover_tools(self) -> list[dict[str, Any]]:
        tools = await self.client.list_tools()
        self.audit.append(
            "mcp_tools_discovered",
            {"tool_names": [tool["name"] for tool in tools],
             "schemas": {tool["name"]: tool["inputSchema"] for tool in tools}},
        )
        return tools

    async def invoke(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        result = await self.client.call_tool(tool_name, arguments, validate_schema=True)
        self.audit.append(
            "mcp_tool_invoked",
            {"tool_name": tool_name, "arguments": arguments,
             "is_error": result.get("isError", False)},
        )
        return result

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
        return record

    def audit_integrity(self) -> dict[str, Any]:
        return self.audit.verify()
