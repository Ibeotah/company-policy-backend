### `app/prompts.py`
# **Job:** Holds the instructions sent to Ollama model and builds the user message that contains the sources.
# **Example:** The message lists `[S1] doc_id: 04_business_travel_policy | section: 4 | Accommodation`, followed by the text of that section.


"""Instructions sent to Ollama model and the builder for the user message."""
from app.chunker import Chunk

SYSTEM_PROMPT = """You answer questions about the company policies of Kestrel Nova Ltd.

Rules:
1. Use only the SOURCES in the message. Do not use outside knowledge, general practice, or assumptions.
2. If the SOURCES do not answer the question, set "answerable" to false, "answer" to "", and "citations" to [].
3. If the SOURCES answer the question, set "answerable" to true and write a short, plain-language answer.
4. Add one citation for each fact the answer relies on. Cite only the text the answer needs.
5. Each citation must have "doc_id" and "section" exactly as shown in the SOURCE header.
6. Each "quote" must be copied exactly, word for word, from that SOURCE. Do not paraphrase. Do not change numbers, currency, or punctuation.
7. If the question has several parts and only some are covered, answer the covered parts and say which part the documents do not cover.
8. Reply with JSON only, in this shape:
{"answerable": true or false, "answer": "string", "citations": [{"doc_id": "string", "section": "string", "quote": "string"}]}
"""

def build_user_prompt(question: str, chunks: list[Chunk], repair_notes: list[str] | None = None) -> str:
    lines = ["SOURCES:"]
    for number, chunk in enumerate(chunks, start=1):
        lines.append(f"[S{number}] doc_id: {chunk.doc_id} | section: {chunk.section} | {chunk.section_title}")
        lines.append(chunk.text)
        lines.append("")

    lines.append(f"QUESTION: {question}")

    if repair_notes:
        lines.append("")
        lines.append("Your previous reply had these problems. Fix them in this reply:")
        lines.extend(f"- {note}" for note in repair_notes)
        lines.append("Copy every quote exactly from the SOURCES above.")

    return "\n".join(lines)