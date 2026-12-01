import pytest

from scite_evidence.research_store import ResearchStore


def test_sqlite_research_summary_is_grouped_by_stage(tmp_path):
    store = ResearchStore(tmp_path / "research.sqlite3")
    store.log_search("adolescent depression", "scite", 12)
    store.log_screening("doi:1", "included", "eligible", stage="full_text")
    store.log_screening("doi:2", "excluded", "wrong population", stage="title_abstract")
    store.log_screening("doi:3", "pending", "awaiting full text", stage="full_text")
    store.log_tool_call("literature_search", {"count": 12})

    summary = store.prisma_summary()
    assert summary["records_identified_reported_by_searches"] == 12
    assert summary["screening_decisions_recorded"] == 3
    assert summary["screening_by_stage"]["full_text"]["included"] == 1
    assert summary["screening_by_stage"]["full_text"]["pending"] == 1
    assert summary["screening_by_stage"]["title_abstract"]["excluded"] == 1
    assert summary["tool_calls_recorded"] == 1
    assert "not PRISMA" not in summary["reporting_note"]


def test_invalid_screening_decision_rejected(tmp_path):
    store = ResearchStore(tmp_path / "research.sqlite3")
    with pytest.raises(ValueError):
        store.log_screening("doi:1", "maybe", "uncertain")



def test_empty_screening_identifier_is_rejected(tmp_path):
    store = ResearchStore(tmp_path / "research.sqlite3")
    with pytest.raises(ValueError, match="non-empty"):
        store.log_screening("", "included", "eligible")


def test_empty_screening_reason_is_rejected(tmp_path):
    store = ResearchStore(tmp_path / "research.sqlite3")
    with pytest.raises(ValueError, match="non-empty"):
        store.log_screening("doi:10.1000/example", "included", "")


def test_negative_search_record_count_is_rejected(tmp_path):
    store = ResearchStore(tmp_path / "research.sqlite3")
    with pytest.raises(ValueError, match="cannot be negative"):
        store.log_search("query", "scite", -1)


def test_duplicate_screening_records_are_not_silently_collapsed(tmp_path):
    store = ResearchStore(tmp_path / "research.sqlite3")
    first = store.log_screening(
        "doi:10.1000/example",
        "pending",
        "title abstract review pending",
        stage="title_abstract",
    )
    second = store.log_screening(
        "doi:10.1000/example",
        "included",
        "eligible for full text",
        stage="full_text",
    )

    assert first != second
    assert store.prisma_summary()["screening_decisions_recorded"] == 2
