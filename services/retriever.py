# ─────────────────────────────────────────────────────────────────
# services/retriever.py — Search ChromaDB for relevant law sections
#
# Takes a query string → ChromaDB embeds it automatically →
# returns top-k law sections with metadata.
# This is the core of the RAG pipeline.
#
# No external embedding service needed — ChromaDB uses its
# built-in all-MiniLM-L6-v2 model to embed queries and documents.
# ─────────────────────────────────────────────────────────────────

from database.chromadb_client import get_collection
from models.schemas import LawSection
from config import settings


async def retrieve_sections(query_text: str) -> list[LawSection]:
    """
    Search the vector database for law sections similar to the query.

    ChromaDB handles embedding the query text internally using its
    default embedding function (all-MiniLM-L6-v2).

    Args:
        query_text: The user's question as plain text

    Returns:
        A list of LawSection objects, ordered by relevance (most relevant first)
    """
    collection = get_collection()

    # Query ChromaDB with text — it embeds automatically
    results = collection.query(
        query_texts=[query_text],
        n_results=settings.TOP_K_RESULTS,
        include=["documents", "metadatas", "distances"],
    )

    if not results or not results["documents"][0]:
        return []

    sections = []
    documents  = results["documents"][0]
    metadatas  = results["metadatas"][0]
    distances  = results["distances"][0]

    for doc, meta, distance in zip(documents, metadatas, distances):

        # ChromaDB cosine distance: 0 = identical, 2 = opposite
        # Convert to a 0-1 relevance score where 1 = most relevant
        relevance_score = round(1 - (distance / 2), 4)

        sections.append(LawSection(
            act=meta.get("act", "Unknown"),
            section=meta.get("section", "Unknown"),
            title=meta.get("title", ""),
            text=doc,
            relevance_score=relevance_score,
        ))

    return sections
