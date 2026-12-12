### `app/pipeline.py`
# **Job:** Runs one question through every step in order: search, similarity gate, Ollama call, citation check, retry, and result.
# **Example:** If the best match scores 0.12, the pipeline refuses at once and never calls Ollama. If Ollama gives a quote that is not in the source, it retries once. If the retry also fails, it raises a 500 error.


"""Runs one question through the answer process, step by step."""
import logging
from dataclasses import dataclass, field

from app.chunker import Chunk
from app.citation_check import check_citations
from app.config import Settings
from app.errors import ModelOutputError, VerificationError
from app.schemas import Citation

logger = logging.getLogger(__name__)

REFUSAL_TEXT = "The policy documents do not contain information about this."
MAX_ATTEMPTS = 2


@dataclass
class AnswerResult:
    answered: bool
    answer: str
    citations: list[Citation] = field(default_factory=list)
    top_score: float = 0.0


def _refusal(top_score: float) -> AnswerResult:
    return AnswerResult(answered=False, answer=REFUSAL_TEXT, citations=[], top_score=top_score)


class AskPipeline:
    def __init__(self, settings: Settings, store, embedder, llm, versions: dict[str, str]):
        self.store = store
        self.embedder = embedder
        self.llm = llm
        self.versions = versions  # doc_id -> current fingerprint
        self.embedding_model = settings.embedding_model
        self.top_k = settings.top_k
        self.threshold = settings.similarity_threshold

    def answer(self, question: str) -> AnswerResult:
        query_vector = self.embedder.embed([question])[0]
        hits = self.store.search(query_vector, self.versions, self.embedding_model, self.top_k)

        if not hits:
            logger.info("No indexed chunks found; refusing")
            return _refusal(0.0)

        top_score = hits[0][1]
        if top_score < self.threshold:
            logger.info("Top score %.3f is below threshold %.3f; refusing", top_score, self.threshold)
            return _refusal(top_score)

        chunks = [chunk for chunk, _ in hits]
        return self._generate_checked_answer(question, chunks, top_score)

    def _generate_checked_answer(self, question: str, chunks: list[Chunk], top_score: float) -> AnswerResult:
        problems: list[str] = []

        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                model_answer = self.llm.generate_answer(question, chunks, problems or None)
            except ModelOutputError as exc:
                problems = [str(exc)]
                logger.warning("Attempt %d: unusable reply (%s)", attempt, exc)
                continue

            if not model_answer.answerable:
                # The model judged that the documents do not cover the question. This is a real refusal.
                return _refusal(top_score)

            answer_text = (model_answer.answer or "").strip()
            problems = check_citations(model_answer.citations, chunks)
            if not model_answer.citations:
                problems.append("no citations were given")
            if not answer_text:
                problems.append("the answer text was empty")

            if not problems:
                return AnswerResult(
                    answered=True,
                    answer=answer_text,
                    citations=list(model_answer.citations),
                    top_score=top_score,
                )

            logger.warning("Attempt %d: citation check failed: %s", attempt, "; ".join(problems))

        # Both attempts failed. This is a technical failure, not a refusal.
        raise VerificationError()


