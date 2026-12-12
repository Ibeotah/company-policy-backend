### `tests/test_citation_check.py`
# **Job:** Checks the citation rules: an exact quote passes, markdown is ignored, a changed word fails, and an unknown section fails.


from app.chunker import Chunk
from app.citation_check import check_citations
from app.schemas import Citation

CHUNK = Chunk(
    doc_id="04_business_travel_policy",
    doc_title="Business Travel Policy",
    section="4",
    section_title="Accommodation",
    text="Domestic hotels: maximum **NGN 80,000 per night**.",
    chunk_index=0,
)


def _citation(quote: str, section: str = "4") -> Citation:
    return Citation(doc_id="04_business_travel_policy", section=section, quote=quote)


def test_exact_quote_passes():
    assert check_citations([_citation("Domestic hotels: maximum NGN 80,000 per night.")], [CHUNK]) == []


def test_markdown_symbols_are_ignored():
    assert check_citations([_citation("Domestic hotels: maximum **NGN 80,000 per night**.")], [CHUNK]) == []


def test_changed_word_fails():
    problems = check_citations([_citation("Domestic hotels: maximum NGN 90,000 per night.")], [CHUNK])
    assert problems


def test_unknown_section_fails():
    problems = check_citations([_citation("Domestic hotels: maximum NGN 80,000 per night.", section="9")], [CHUNK])
    assert problems