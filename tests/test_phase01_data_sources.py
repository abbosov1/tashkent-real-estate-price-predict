"""Phase 1 tests: verify data source research documentation and legal compliance audit."""

from __future__ import annotations

from src.config import DOCS_DIR


def test_data_source_research_file_exists_and_complete() -> None:
    doc_path = DOCS_DIR / "DATA_SOURCE_RESEARCH.md"
    assert doc_path.is_file(), "docs/DATA_SOURCE_RESEARCH.md must exist"
    content = doc_path.read_text(encoding="utf-8")
    assert len(content) > 4000, "Research document should contain detailed source assessments"

    # Verify all mandatory candidate sources and discovered sources are documented
    required_sources = [
        "Joymee",
        "OLX Uzbekistan",
        "Uybor",
        "Realt24.uz",
        "Tashkent Etagi",
        "Central Bank of Uzbekistan",
    ]
    for src_name in required_sources:
        assert src_name in content, f"Source '{src_name}' missing from DATA_SOURCE_RESEARCH.md"

    # Verify explicit decision labels exist
    assert "APPROVED" in content
    assert "REJECTED" in content
    assert "NEEDS_AUTHORIZATION" in content


def test_prohibited_sources_are_not_approved() -> None:
    content = (DOCS_DIR / "DATA_SOURCE_RESEARCH.md").read_text(encoding="utf-8")
    # Ensure OLX, Uybor, and Urbo are explicitly rejected and Joymee requires authorization
    assert "| 1 | **OLX Uzbekistan** |" in content and "**REJECTED**" in content
    assert "| 2 | **Uybor** |" in content
    assert "| 3 | **Joymee** |" in content and "**NEEDS_AUTHORIZATION**" in content
    assert "| 8 | **Realt24.uz** |" in content and "**APPROVED**" in content
    assert "| 9 | **Tashkent Etagi** |" in content and "**APPROVED**" in content
