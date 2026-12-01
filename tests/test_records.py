from scite_evidence.records import (
    CitationContext,
    EditorialStatus,
    EvidenceRecord,
    ScreeningDecision,
    ScreeningRecord,
)


def test_unknown_defaults_are_conservative():
    record = EvidenceRecord(identifier="10.1234/example")
    assert record.citation_context is CitationContext.UNKNOWN
    assert record.editorial_status is EditorialStatus.UNKNOWN
    assert record.full_text_read is False


def test_screening_enum_serializes():
    record = ScreeningRecord("id-1", ScreeningDecision.EXCLUDED, "outside scope")
    assert record.to_dict()["decision"] == "excluded"
