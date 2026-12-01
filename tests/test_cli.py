import argparse
import asyncio
import json

from scite_evidence.audit import AuditLog
from scite_evidence.cli import _run


def test_verify_audit_does_not_require_scite_token(tmp_path, monkeypatch, capsys):
    audit_path = tmp_path / "offline.jsonl"
    AuditLog(audit_path).append("test_event", {"ok": True})
    monkeypatch.setenv("SCITE_AUDIT_PATH", str(audit_path))
    monkeypatch.delenv("SCITE_API_TOKEN", raising=False)

    exit_code = asyncio.run(_run(argparse.Namespace(command="verify-audit")))

    output = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert output["valid"] is True
    assert output["events"] == 1


def test_research_summary_does_not_require_scite_token(tmp_path, monkeypatch, capsys):
    from scite_evidence.research_store import ResearchStore

    db_path = tmp_path / "offline-research.sqlite3"
    ResearchStore(db_path).log_screening("doi:offline", "pending", "awaiting review")
    monkeypatch.setenv("SCITE_RESEARCH_DB_PATH", str(db_path))
    monkeypatch.delenv("SCITE_API_TOKEN", raising=False)

    exit_code = asyncio.run(_run(argparse.Namespace(command="research-summary")))

    output = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert output["screening_decisions_recorded"] == 1
