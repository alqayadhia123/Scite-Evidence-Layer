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



def test_modified_audit_payload_is_reported_as_hash_mismatch(tmp_path):
    path = tmp_path / "events.jsonl"
    log = AuditLog(path)
    log.append("event", {"decision": "included"})

    entry = json.loads(path.read_text(encoding="utf-8"))
    entry["payload"]["decision"] = "excluded"
    path.write_text(json.dumps(entry) + "\n", encoding="utf-8")

    result = log.verify()
    assert result["valid"] is False
    assert result["line"] == 1
    assert result["reason"] == "event_hash mismatch"


def test_modified_previous_hash_is_detected_in_second_event(tmp_path):
    path = tmp_path / "events.jsonl"
    log = AuditLog(path)
    log.append("first", {"record": "one"})
    log.append("second", {"record": "two"})

    entries = [json.loads(line) for line in path.read_text().splitlines()]
    entries[1]["previous_hash"] = "f" * 64
    path.write_text(
        "\n".join(json.dumps(entry) for entry in entries) + "\n",
        encoding="utf-8",
    )

    result = log.verify()
    assert result["valid"] is False
    assert result["line"] == 2
    assert result["reason"] == "previous_hash mismatch"
