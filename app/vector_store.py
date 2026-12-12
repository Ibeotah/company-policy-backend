### `app/vector_store.py`
# **Job:** Every Qdrant operation lives here: create the collection, count, upload, delete, list, and search.
# **Example:** `search` returns the 5 closest chunks, but only chunks from the current version of each file.


"""Stores policy chunks in Qdrant Cloud and searches them. All Qdrant calls live here."""
import logging
import uuid

from qdrant_client import QdrantClient, models

from app.chunker import Chunk
from app.errors import IndexingError

logger = logging.getLogger(__name__)

BATCH_SIZE = 64
POINT_NAMESPACE = uuid.uuid5(uuid.NAMESPACE_URL, "company-policy-qa")

# Payload field names stored with each point
DOC_ID = "doc_id"
FILE_SHA256 = "file_sha256"
EMBEDDING_MODEL = "embedding_model"


def make_point_id(doc_id: str, file_sha256: str, embedding_model: str, chunk: Chunk) -> str:
    """The same version and chunk always produce the same ID, so re-uploads overwrite instead of duplicating."""
    key = f"{doc_id}|{file_sha256}|{embedding_model}|{chunk.section}|{chunk.chunk_index}"
    return str(uuid.uuid5(POINT_NAMESPACE, key))


def _match(key: str, value: str) -> models.FieldCondition:
    return models.FieldCondition(key=key, match=models.MatchValue(value=value))


def _version_filter(doc_id: str, file_sha256: str, embedding_model: str) -> models.Filter:
    return models.Filter(
        must=[
            _match(DOC_ID, doc_id),
            _match(FILE_SHA256, file_sha256),
            _match(EMBEDDING_MODEL, embedding_model),
        ]
    )


def _chunk_from_payload(payload: dict) -> Chunk:
    return Chunk(
        doc_id=payload[DOC_ID],
        doc_title=payload["doc_title"],
        section=payload["section"],
        section_title=payload["section_title"],
        text=payload["text"],
        chunk_index=payload["chunk_index"],
    )


class QdrantStore:
    def __init__(self, url: str, api_key: str, collection: str):
        self.collection = collection
        self.client = QdrantClient(url=url, api_key=api_key, timeout=60)

    def ensure_collection(self, vector_size: int) -> None:
        """Creates the collection if it is missing. Never deletes anything."""
        if self.client.collection_exists(self.collection):
            existing = self.client.get_collection(self.collection).config.params.vectors
            if getattr(existing, "size", vector_size) != vector_size:
                raise IndexingError(
                    f"collection '{self.collection}' stores vectors of size {existing.size}, "
                    f"but the embedding model produces {vector_size}. "
                    "Run: python -m scripts.build_index --recreate"
                )
        else:
            self.client.create_collection(
                collection_name=self.collection,
                vectors_config=models.VectorParams(size=vector_size, distance=models.Distance.COSINE),
            )
            logger.info("Created collection '%s' (vector size %d)", self.collection, vector_size)

        for field_name in (DOC_ID, FILE_SHA256, EMBEDDING_MODEL):
            self.client.create_payload_index(
                collection_name=self.collection,
                field_name=field_name,
                field_schema=models.PayloadSchemaType.KEYWORD,
            )

    def recreate_collection(self, vector_size: int) -> None:
        """Deletes the whole collection. Used only by build_index --recreate."""
        if self.client.collection_exists(self.collection):
            self.client.delete_collection(self.collection)
        self.ensure_collection(vector_size)

    def count_chunks(self, doc_id: str, file_sha256: str, embedding_model: str) -> int:
        flt = _version_filter(doc_id, file_sha256, embedding_model)
        return self.client.count(collection_name=self.collection, count_filter=flt, exact=True).count

    def upsert_chunks(self, chunks: list[Chunk], vectors: list[list[float]], file_sha256: str, embedding_model: str) -> None:
        points = [
            models.PointStruct(
                id=make_point_id(chunk.doc_id, file_sha256, embedding_model, chunk),
                vector=vector,
                payload={
                    DOC_ID: chunk.doc_id,
                    FILE_SHA256: file_sha256,
                    EMBEDDING_MODEL: embedding_model,
                    "doc_title": chunk.doc_title,
                    "section": chunk.section,
                    "section_title": chunk.section_title,
                    "chunk_index": chunk.chunk_index,
                    "text": chunk.text,
                },
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        for start in range(0, len(points), BATCH_SIZE):
            self.client.upsert(
                collection_name=self.collection,
                points=points[start:start + BATCH_SIZE],
                wait=True,
            )

    def delete_outdated_chunks(self, doc_id: str, file_sha256: str, embedding_model: str) -> None:
        """Deletes chunks of this document that are NOT the current version. Other documents are untouched."""
        flt = models.Filter(
            must=[_match(DOC_ID, doc_id)],
            must_not=[
                models.Filter(must=[_match(FILE_SHA256, file_sha256), _match(EMBEDDING_MODEL, embedding_model)])
            ],
        )
        self.client.delete(
            collection_name=self.collection,
            points_selector=models.FilterSelector(filter=flt),
            wait=True,
        )

    def list_doc_ids(self) -> set[str]:
        found: set[str] = set()
        offset = None
        while True:
            points, offset = self.client.scroll(
                collection_name=self.collection,
                limit=256,
                offset=offset,
                with_payload=[DOC_ID],
                with_vectors=False,
            )
            for point in points:
                if point.payload and DOC_ID in point.payload:
                    found.add(point.payload[DOC_ID])
            if offset is None:
                return found

    def delete_documents(self, doc_ids: set[str]) -> None:
        flt = models.Filter(must=[models.FieldCondition(key=DOC_ID, match=models.MatchAny(any=sorted(doc_ids)))])
        self.client.delete(
            collection_name=self.collection,
            points_selector=models.FilterSelector(filter=flt),
            wait=True,
        )

    def search(
        self,
        vector: list[float],
        versions: dict[str, str],
        embedding_model: str,
        limit: int,
    ) -> list[tuple[Chunk, float]]:
        """Searches only the current version of each document (versions maps doc_id to its current fingerprint)."""
        if not versions:
            return []
        query_filter = models.Filter(
            should=[_version_filter(doc_id, sha, embedding_model) for doc_id, sha in versions.items()]
        )
        response = self.client.query_points(
            collection_name=self.collection,
            query=vector,
            query_filter=query_filter,
            limit=limit,
            with_payload=True,
        )
        return [(_chunk_from_payload(point.payload), point.score) for point in response.points]
