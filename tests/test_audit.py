import json

from scite_evidence.audit import AuditLog


def test_hash_chain_verifies(tmp_path):
    log = AuditLog(tmp_path / "events.jsonl")
    log.append("first", {"query": "test"})
    log.append("second", {"api_token": "must-not-leak"})
    assert log.verify()["valid"] is True
    content = (tmp_path / "events.jsonl").read_text()
    assert "must-not-leak" not in content
    assert "[REDACTED]" in content


def test_tampering_is_detected(tmp_path):
    path = tmp_path / "events.jsonl"
    log = AuditLog(path)
    log.append("event", {"value": 1})
    entry = json.loads(path.read_text())
    entry["payload"]["value"] = 2
    path.write_text(json.dumps(entry) + "\n")
    assert log.verify()["valid"] is False
