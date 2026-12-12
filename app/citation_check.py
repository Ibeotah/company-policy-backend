### `app/citation_check.py`
# **Job:** Confirms that each citation points to a retrieved chunk and that its quote appears in that chunk.
# **Example:** The source reads `**NGN 80,000 per night**`. The quote `NGN 80,000 per night` passes, because `**` is ignored. The quote `NGN 90,000 per night` fails.


"""Checks that each citation matches a retrieved chunk and that its quote appears in that chunk."""
import re

from app.chunker import Chunk
from app.schemas import Citation

_MARKUP = re.compile(r"\*\*|[*#\-]")
_SPACES = re.compile(r"\s+")


def normalise(text: str) -> str:
    """Removes markdown symbols and collapses spaces, so formatting differences do not matter."""
    text = _MARKUP.sub("", text)
    return _SPACES.sub(" ", text).strip()


def check_citations(citations: list[Citation], chunks: list[Chunk]) -> list[str]:
    """Returns a list of problems. An empty list means every citation is valid."""
    problems: list[str] = []
    for citation in citations:
        candidates = [
            chunk for chunk in chunks
            if chunk.doc_id == citation.doc_id and chunk.section == citation.section
        ]
        if not candidates:
            problems.append(f"{citation.doc_id} section {citation.section} is not among the sources")
            continue

        quote = normalise(citation.quote)
        if not quote:
            problems.append(f"empty quote for {citation.doc_id} section {citation.section}")
            continue

        if not any(quote in normalise(chunk.text) for chunk in candidates):
            problems.append(
                f'quote not found word for word in {citation.doc_id} section {citation.section}: "{citation.quote[:80]}"'
            )
    return problems