### `app/chunker.py`
# **Job:** Splits one policy document into chunks. Each `## N. Title` section becomes one chunk. Very long sections are split again, and each piece keeps the same section number.
# **Example:** `## 4. Requesting leave` becomes a chunk with `section="4"` and `section_title="Requesting leave"`.


"""Splits one policy document into chunks, one per numbered section."""
import re
from dataclasses import dataclass

MAX_CHUNK_CHARS = 800

SECTION_HEADING = re.compile(r"^##\s+(\d+)\.\s+(.+?)\s*$")
DOCUMENT_TITLE = re.compile(r"^#\s+(.+?)\s*$")


@dataclass(frozen=True)
class Chunk:
    doc_id: str
    doc_title: str
    section: str        # for example "4"
    section_title: str  # for example "Requesting leave"
    text: str           # section body; used in search results and the quote check
    chunk_index: int    # 0 normally; 1, 2, ... when a long section was split

    @property
    def embedding_text(self) -> str:
        """Text sent to the embedding model. Adds the title so the search understands the topic."""
        return f"{self.doc_title} | Section {self.section}: {self.section_title}\n{self.text}"


def split_document(doc_id: str, markdown: str) -> list[Chunk]:
    doc_title = doc_id
    title_found = False
    sections: list[tuple[str, str, list[str]]] = []  # (number, title, body lines)

    for line in markdown.splitlines():
        heading = SECTION_HEADING.match(line)
        if heading:
            sections.append((heading.group(1), heading.group(2), []))
        elif not sections:
            # Lines before the first section: take the H1 title, ignore everything else.
            title = DOCUMENT_TITLE.match(line)
            if title and not title_found:
                doc_title = title.group(1)
                title_found = True
        else:
            sections[-1][2].append(line)

    chunks: list[Chunk] = []
    for number, title, body in sections:
        for index, text in enumerate(_split_lines(body, MAX_CHUNK_CHARS)):
            chunks.append(
                Chunk(
                    doc_id=doc_id,
                    doc_title=doc_title,
                    section=number,
                    section_title=title,
                    text=text,
                    chunk_index=index,
                )
            )
    return chunks


def _split_lines(lines: list[str], limit: int) -> list[str]:
    """Groups whole lines into pieces no longer than limit. Never cuts a line in half."""
    pieces: list[str] = []
    current: list[str] = []
    for raw_line in lines:
        line = raw_line.rstrip()
        if not line.strip():
            continue
        if current and len("\n".join(current + [line])) > limit:
            pieces.append("\n".join(current))
            current = []
        current.append(line)
    if current:
        pieces.append("\n".join(current))
    return pieces