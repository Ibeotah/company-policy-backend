### `app/startup.py`
# **Job:** Builds the shared parts (loader, embedder, Qdrant store, Ollama client, pipeline) and runs startup indexing.
# **Example:** With `AUTO_INDEX_ON_STARTUP=true`, the server finishes indexing changed files before it accepts any requests.


"""Builds the shared parts of the app and runs startup indexing."""
import logging

from app.chunker import split_document
from app.config import Settings
from app.embedder import Embedder
from app.indexer import sync_index
from app.ollama_client import OllamaClient
from app.loader import load_policy_documents
from app.pipeline import AskPipeline
from app.vector_store import QdrantStore

logger = logging.getLogger(__name__)


def build_pipeline(settings: Settings) -> AskPipeline:
    documents = load_policy_documents(settings.policy_dir)
    embedder = Embedder(settings.embedding_model)
    store = QdrantStore(settings.qdrant_url, settings.qdrant_api_key, settings.qdrant_collection)

    if settings.auto_index_on_startup:
        report = sync_index(store, embedder, documents, settings.embedding_model)
        logger.info(
            "Index ready. Re-indexed: %s. Unchanged: %d. Removed: %s.",
            ", ".join(report.indexed) or "none",
            len(report.skipped),
            ", ".join(report.removed) or "none",
        )
    else:
        store.ensure_collection(embedder.dimension)
        _warn_about_stale_documents(store, documents, settings.embedding_model)

    versions = {doc.doc_id: doc.sha256 for doc in documents}
    llm = OllamaClient(settings.ollama_url, settings.ollama_model, settings.llm_timeout_seconds)
    return AskPipeline(settings, store, embedder, llm, versions)


def _warn_about_stale_documents(store: QdrantStore, documents, embedding_model: str) -> None:
    for doc in documents:
        expected = len(split_document(doc.doc_id, doc.text))
        if store.count_chunks(doc.doc_id, doc.sha256, embedding_model) != expected:
            logger.warning(
                "%s is not indexed for its current content. Run: python -m scripts.build_index",
                doc.doc_id,
            )