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
