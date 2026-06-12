# ─────────────────────────────────────────────────────────────────
# ingest.py — One-time script to load law sections into ChromaDB
#
# Run this BEFORE starting the API server.
# Only needs to be re-run when you add new law data.
#
# Supported input formats:
#   CSV  — columns: act, section, title, text
#   JSON — list of objects. Two layouts are supported:
#          (a) {"act":..., "section":..., "title":..., "text":...}
#          (b) {"question":..., "answer":...}          ← QA dataset
#          (c) {"case_name":..., "question":..., "answer":...} ← case law
#
# Usage:
#   python ingest.py --file data/ipc.csv
#   python ingest.py --file data/ipc_qa.json --format json --act IPC
#   python ingest.py --file data/constitution_qa.json --format json --act CONSTITUTION
#   python ingest.py --file data/crpc_qa.json --format json --act CRPC
#   python ingest.py --file "data/IndicLegalQA Dataset_10K.json" --format json --act CASE_LAW
#   python ingest.py --file data/ipc.csv --clear   (clears existing data first)
# ─────────────────────────────────────────────────────────────────

import argparse
import json
import pandas as pd
import chromadb
from chromadb.config import Settings as ChromaSettings

# Load config
import sys
sys.path.insert(0, ".")
from config import settings


# ── Settings ───────────────────────────────────────────────────────
CHUNK_SIZE = 500         # max characters per chunk
BATCH_SIZE = 50          # how many chunks to embed + insert at once


# ── Chunking ───────────────────────────────────────────────────────

def chunk_text(text: str, max_chars: int = CHUNK_SIZE) -> list[str]:
    """
    Split long section text into smaller chunks.
    Splits on sentence boundaries where possible.
    """
    if len(text) <= max_chars:
        return [text]

    chunks = []
    sentences = text.replace("\n", " ").split(". ")
    current = ""

    for sentence in sentences:
        if len(current) + len(sentence) + 2 <= max_chars:
            current += sentence + ". "
        else:
            if current:
                chunks.append(current.strip())
            current = sentence + ". "

    if current:
        chunks.append(current.strip())

    return chunks if chunks else [text[:max_chars]]


# ── Data loaders ───────────────────────────────────────────────────

def load_csv(file_path: str) -> pd.DataFrame:
    """
    Load a CSV file and validate that it has the required columns.
    Required columns: act, section, title, text
    """
    df = pd.read_csv(file_path)
    required_columns = {"act", "section", "title", "text"}
    missing = required_columns - set(df.columns)
    if missing:
        raise ValueError(
            f"CSV is missing columns: {missing}. Required: {required_columns}"
        )
    df = df.dropna(subset=["text"])
    return df


def load_json(file_path: str, act_name: str) -> pd.DataFrame:
    """
    Load a JSON file and normalise it into a DataFrame with columns:
        act, section, title, text

    Supports three JSON layouts that are present in this project:

    Layout A — full law section:
        {"act": "IPC", "section": "498A", "title": "...", "text": "..."}

    Layout B — plain QA dataset (constitution_qa.json, ipc_qa.json, crpc_qa.json):
        {"question": "...", "answer": "..."}
        → act = <act_name arg>, section = "QA", title = question, text = answer

    Layout C — case-law QA dataset (IndicLegalQA Dataset_10K.json):
        {"case_name": "...", "judgment_date": "...", "question": "...", "answer": "..."}
        → act = <act_name arg>, section = case_name, title = question, text = answer
    """
    with open(file_path, encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, list) or not data:
        raise ValueError("JSON file must be a non-empty list of objects.")

    first = data[0]
    keys  = set(first.keys())

    rows = []

    # Layout A — already has all required fields
    if {"act", "section", "title", "text"}.issubset(keys):
        print("   Detected JSON layout: full law sections (act/section/title/text)")
        for item in data:
            rows.append({
                "act":     item.get("act", act_name),
                "section": item.get("section", "N/A"),
                "title":   item.get("title", ""),
                "text":    item.get("text", ""),
            })

    # Layout C — case law with case_name
    elif {"case_name", "question", "answer"}.issubset(keys):
        print("   Detected JSON layout: case-law QA (case_name / question / answer)")
        for item in data:
            q = item.get("question", "")
            a = item.get("answer", "")
            combined_text = f"Q: {q}\nA: {a}"
            rows.append({
                "act":     act_name,
                "section": item.get("case_name", "Unknown Case"),
                "title":   q,
                "text":    combined_text,
            })

    # Layout B — plain QA
    elif {"question", "answer"}.issubset(keys):
        print("   Detected JSON layout: plain QA (question / answer)")
        for i, item in enumerate(data):
            q = item.get("question", "")
            a = item.get("answer", "")
            # Combine Q+A into text so ChromaDB can search the full context
            combined_text = f"Q: {q}\nA: {a}"
            rows.append({
                "act":     act_name,
                "section": f"QA_{i+1}",
                "title":   q,
                "text":    combined_text,
            })

    else:
        raise ValueError(
            f"Unrecognised JSON layout. Found keys: {keys}. "
            "Expected one of:\n"
            "  (a) act, section, title, text\n"
            "  (b) question, answer\n"
            "  (c) case_name, question, answer"
        )

    df = pd.DataFrame(rows)
    df = df.dropna(subset=["text"])
    df = df[df["text"].str.strip() != ""]
    return df



# ── Main ingestion ─────────────────────────────────────────────────

def ingest(file_path: str, fmt: str = "csv", act_name: str = "UNKNOWN", clear_first: bool = False):
    print(f"\nLoading: {file_path}  (format: {fmt})")

    # Load data
    if fmt == "csv":
        df = load_csv(file_path)
    elif fmt == "json":
        df = load_json(file_path, act_name=act_name)
    else:
        raise ValueError(f"Unknown format: '{fmt}'. Use 'csv' or 'json'.")

    print(f"Loaded {len(df)} records")

    # Connect to ChromaDB
    client = chromadb.PersistentClient(
        path=settings.CHROMA_PERSIST_PATH,
        settings=ChromaSettings(anonymized_telemetry=False),
    )

    if clear_first:
        print("Clearing existing collection...")
        client.delete_collection(settings.CHROMA_COLLECTION_NAME)

    collection = client.get_or_create_collection(
        name=settings.CHROMA_COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )

    # Process rows
    all_chunks = []
    all_metadatas = []
    all_ids = []

    for idx, row in df.iterrows():
        chunks = chunk_text(str(row["text"]))
        for i, chunk in enumerate(chunks):
            # Include 'idx' to ensure uniqueness when multiple QAs have the same section/case_name
            chunk_id = f"{row['act']}_{row['section']}_{idx}_{i}".replace(" ", "_")
            all_chunks.append(chunk)
            all_metadatas.append({
                "act":     str(row["act"]),
                "section": str(row["section"]),
                "title":   str(row.get("title", "")),
            })
            all_ids.append(chunk_id)

    print(f"Total chunks to embed: {len(all_chunks)}")
    print(f"Embedding: ChromaDB built-in (all-MiniLM-L6-v2)")
    print("This may take a few minutes...\n")

    # Process in batches — ChromaDB handles embedding automatically
    for i in range(0, len(all_chunks), BATCH_SIZE):
        batch_chunks    = all_chunks[i : i + BATCH_SIZE]
        batch_metadatas = all_metadatas[i : i + BATCH_SIZE]
        batch_ids       = all_ids[i : i + BATCH_SIZE]

        collection.upsert(
            ids=batch_ids,
            documents=batch_chunks,
            metadatas=batch_metadatas,
        )

        print(f"  Processed {min(i + BATCH_SIZE, len(all_chunks))} / {len(all_chunks)} chunks")

    print(f"\nIngestion complete! {len(all_chunks)} chunks stored in ChromaDB.")
    print(f"Stored at: {settings.CHROMA_PERSIST_PATH}")


# ── CLI ────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest law sections into ChromaDB")
    parser.add_argument("--file", required=True, help="Path to data file (CSV or JSON)")
    parser.add_argument(
        "--format",
        choices=["csv", "json"],
        default="csv",
        help="Input file format: 'csv' (default) or 'json'",
    )
    parser.add_argument(
        "--act",
        default="UNKNOWN",
        help=(
            "Act name to tag records with when using --format json and the JSON "
            "file does not already have an 'act' field. "
            "Examples: IPC, CRPC, CONSTITUTION, CASE_LAW"
        ),
    )
    parser.add_argument(
        "--clear",
        action="store_true",
        help="Clear the existing collection before ingesting",
    )
    args = parser.parse_args()

    ingest(args.file, fmt=args.format, act_name=args.act, clear_first=args.clear)
