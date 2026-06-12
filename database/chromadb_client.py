# ─────────────────────────────────────────────────────────────────
# database/chromadb_client.py — ChromaDB connection and collection
#
# ChromaDB stores law section vectors on disk.
# The collection is created once during ingestion (ingest.py).
# This file just provides the connection for the retriever to use.
# ─────────────────────────────────────────────────────────────────

import chromadb
from chromadb.config import Settings as ChromaSettings
from config import settings

# Module-level client — created once, reused across all requests
_client = None
_collection = None


def get_chroma_client() -> chromadb.PersistentClient:
    """Return the ChromaDB client (creates it on first call)."""
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_PATH,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
    return _client


def get_collection():
    """
    Return the law sections collection.
    If the collection doesn't exist yet, it will be created empty.
    Run ingest.py to populate it with law data.
    """
    global _collection
    if _collection is None:
        client = get_chroma_client()
        _collection = client.get_or_create_collection(
            name=settings.CHROMA_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},  # cosine similarity for text
        )
    return _collection
