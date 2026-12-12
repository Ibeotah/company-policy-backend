### `app/indexer.py`
# **Job:** Keeps Qdrant in step with the policy files. It decides which files to re-index and does the replacement safely.
# **Example:** You edit one file. Only that file is re-embedded. The other nine are skipped. Old chunks are deleted only after the new ones are all uploaded.


"""Keeps Qdrant in step with the policy files, re-indexing only what changed."""
import logging
from dataclasses import dataclass, field

from app.chunker import split_document
from app.embedder import Embedder
from app.errors import IndexingError
from app.loader import PolicyDocument
from app.vector_store import QdrantStore

logger = logging.getLogger(__name__)


@dataclass
class IndexReport:
    indexed: list[str] = field(default_factory=list)   # new or changed, re-embedded
    skipped: list[str] = field(default_factory=list)   # unchanged, not re-embedded
    removed: list[str] = field(default_factory=list)   # no longer in the policy folder
    chunks_uploaded: int = 0


def sync_index(
    store: QdrantStore,
    embedder: Embedder,
    documents: list[PolicyDocument],
    embedding_model: str,
    recreate: bool = False,
) -> IndexReport:
    if recreate:
        store.recreate_collection(embedder.dimension)
    else:
        store.ensure_collection(embedder.dimension)

    report = IndexReport()

    for doc in documents:
        chunks = split_document(doc.doc_id, doc.text)
        if not chunks:
            raise IndexingError(f"{doc.doc_id}: no numbered sections (## 1. Title) were found")

        stored = store.count_chunks(doc.doc_id, doc.sha256, embedding_model)
        if stored == len(chunks):
            report.skipped.append(doc.doc_id)
        else:
            # Step A: embed and upload the new version. Old chunks are still in place.
            vectors = embedder.embed([chunk.embedding_text for chunk in chunks])
            store.upsert_chunks(chunks, vectors, doc.sha256, embedding_model)

            # Step B: confirm the upload is complete before anything is deleted.
            stored_after = store.count_chunks(doc.doc_id, doc.sha256, embedding_model)
            if stored_after != len(chunks):
                raise IndexingError(
                    f"{doc.doc_id}: expected {len(chunks)} chunks in Qdrant, found {stored_after}. "
                    "Old chunks were kept. Run the index again."
                )
            report.indexed.append(doc.doc_id)
            report.chunks_uploaded += len(chunks)
            logger.info("Re-indexed %s (%d chunks)", doc.doc_id, len(chunks))

        # Step C: the current version is complete, so older versions of this document can go.
        store.delete_outdated_chunks(doc.doc_id, doc.sha256, embedding_model)

    removed = store.list_doc_ids() - {doc.doc_id for doc in documents}
    if removed:
        store.delete_documents(removed)
        report.removed = sorted(removed)
        logger.info("Removed chunks for deleted files: %s", ", ".join(report.removed))

    return report