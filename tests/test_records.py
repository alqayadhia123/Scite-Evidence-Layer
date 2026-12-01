from scite_evidence.records import (
    CitationContext, EditorialStatus, EvidenceRecord, ScreeningDecision, ScreeningRecord
)


def test_missing_evidence_defaults_to_unknown():
    record = EvidenceRecord(identifier="10.1234/example")
    assert record.citation_context is CitationContext.UNKNOWN
    assert record.editorial_status is EditorialStatus.UNKNOWN
    assert record.full_text_read is False


def test_screening_record_serializes_enum():
    record = ScreeningRecord("id-1", ScreeningDecision.EXCLUDED, "outside scope")
    assert record.to_dict()["decision"] == "excluded"
