### `scripts/build_index.py`
# **Job:** Runs the indexer by hand from the command line and prints what changed.
# **Example:** `python -m scripts.build_index --recreate` deletes the collection and rebuilds all 10 documents.


"""Command-line entry point for the policy indexer."""
import argparse
import logging

from app.config import get_settings
from app.embedder import Embedder
from app.indexer import sync_index
from app.loader import load_policy_documents
from app.vector_store import QdrantStore


def main() -> None:
    parser = argparse.ArgumentParser(description="Update the policy index in Qdrant.")
    parser.add_argument(
        "--recreate",
        action="store_true",
        help="delete the whole collection and index every document",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    settings = get_settings()

    documents = load_policy_documents(settings.policy_dir)
    embedder = Embedder(settings.embedding_model)
    store = QdrantStore(settings.qdrant_url, settings.qdrant_api_key, settings.qdrant_collection)

    report = sync_index(store, embedder, documents, settings.embedding_model, recreate=args.recreate)

    print(f"Re-indexed: {', '.join(report.indexed) or 'none'} ({report.chunks_uploaded} chunks)")
    print(f"Unchanged:  {len(report.skipped)} file(s), skipped")
    print(f"Removed:    {', '.join(report.removed) or 'none'}")


if __name__ == "__main__":
    main()