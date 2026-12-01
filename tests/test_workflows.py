import pytest

from scite_evidence.records import ScreeningDecision
from scite_evidence.workflows import EvidenceWorkflow


class FakeClient:
    async def list_tools(self):
        return [{"name": "search", "inputSchema": {"type": "object"}}]

    async def call_tool(self, name, arguments, validate_schema=True):
        return {"isError": False, "content": [{"type": "text", "text": "ok"}]}


def test_screening_decision_is_audited(tmp_path):
    from scite_evidence.audit import AuditLog
    workflow = EvidenceWorkflow(FakeClient(), AuditLog(tmp_path / "audit.jsonl"))
    workflow.record_screening("doi:abc", ScreeningDecision.EXCLUDED, "outside scope")
    assert workflow.audit_integrity()["events"] == 1


def test_empty_reason_rejected(tmp_path):
    from scite_evidence.audit import AuditLog
    workflow = EvidenceWorkflow(FakeClient(), AuditLog(tmp_path / "audit.jsonl"))
    with pytest.raises(ValueError):
        workflow.record_screening("doi:abc", "excluded", " ")
