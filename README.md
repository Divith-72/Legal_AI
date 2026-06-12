# ⚖️ LegalAI India — RAG-Based Legal Information Assistant

> AI-powered legal information assistant for Indian law. Retrieves relevant statutes and generates plain-language explanations. **Not a substitute for a licensed lawyer.**

---

## What This Does

A user asks a legal question in plain English (or Hindi — post-MVP).  
The system retrieves the most relevant law sections from a local vector database,  
then sends those sections + the question to an LLM to generate a grounded, plain-language answer.  
The LLM is strictly instructed to answer **only** from retrieved sections — never from its own training data.

---

## Architecture

```
User (React)
    │
    ▼
FastAPI Backend
    ├── Guardrails Check         → reject harmful queries immediately
    ├── Embedder                 → convert query to vector (Ollama / nomic-embed-text)
    ├── Retriever                → search ChromaDB → top-k law sections
    ├── Prompt Builder           → assemble: history + sections + query
    ├── LLM Caller               → OpenRouter API → streamed response
    └── Session Logger           → save exchange to SQLite / PostgreSQL
```

---

## Tech Stack

| Layer         | Technology                        | Purpose                          |
|---------------|-----------------------------------|----------------------------------|
| Backend       | FastAPI (Python)                  | API server, async, clean         |
| Frontend      | React + Tailwind                  | Chat UI                          |
| Vector DB     | ChromaDB (persisted to disk)      | Law section embeddings           |
| App DB        | SQLite (dev) / PostgreSQL (prod)  | Sessions, history, logs          |
| Embeddings    | nomic-embed-text via Ollama       | Local, free, offline             |
| LLM API       | OpenRouter                        | Swap models without code changes |

---

## Project Structure

```
law/
├── README.md
├── FRONTEND_GUIDE.md             ← everything the frontend dev needs
├── .env                          ← your secrets (never commit this)
├── .env.example                  ← template to copy from
├── main.py                       ← FastAPI app entry point
├── config.py                     ← ALL settings in one place (swap models/keys here)
├── ingest.py                     ← one-time script to load law data into ChromaDB
├── requirements.txt
│
├── data/                         ← RAG datasets (JSON)
│   ├── constitution_qa.json
│   ├── crpc_qa.json
│   ├── ipc_qa.json
│   ├── IndicLegalQA Dataset_10K.json
│   └── IndicLegalQA Dataset_10K_Revised.json
│
├── models/
│   └── schemas.py                ← Pydantic request/response models
│
├── database/
│   ├── postgres.py               ← SQLite/PostgreSQL connection + session/history queries
│   └── chromadb_client.py        ← ChromaDB connection + collection setup
│
├── services/
│   ├── guardrails.py             ← keyword filter before any processing
│   ├── embedder.py               ← query → vector via Ollama
│   ├── retriever.py              ← vector → top-k law sections from ChromaDB
│   ├── prompt_builder.py         ← assemble final prompt for LLM
│   └── llm.py                    ← OpenRouter API call
│
└── routers/
    └── chat.py                   ← /chat endpoint — ties everything together
```

---

## Quick Start

### 1. Prerequisites

- Python 3.11+
- [Ollama](https://ollama.com) installed and running
- OpenRouter account + API key
- *(Optional)* PostgreSQL — defaults to SQLite for zero-setup dev

### 2. Pull the embedding model

```bash
ollama pull nomic-embed-text
```

### 3. Set up environment

```bash
cp .env.example .env
# Edit .env with your actual values
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Set up the database

By default, the app uses **SQLite** (file-based, zero-setup). No action needed!

For production with PostgreSQL, set in `.env`:
```env
POSTGRES_URL=postgresql://postgres:your_password@localhost:5432/legalai
```
```bash
# Then create the database:
psql -U postgres -c "CREATE DATABASE legalai;"
# Tables are created automatically on first run
```

### 6. Ingest law data into ChromaDB

**From CSV** (columns: `act, section, title, text`):
```bash
python ingest.py --file data/ipc.csv
python ingest.py --file data/crpc.csv --clear   # --clear wipes existing data first
```

**From JSON** (QA datasets included in this repo):
```bash
# Plain QA datasets (question / answer format)
python ingest.py --file data/constitution_qa.json --format json --act CONSTITUTION
python ingest.py --file data/ipc_qa.json           --format json --act IPC
python ingest.py --file data/crpc_qa.json          --format json --act CRPC

# Case-law QA dataset (case_name / question / answer format)
python ingest.py --file "data/IndicLegalQA Dataset_10K.json" --format json --act CASE_LAW
```

The JSON ingester auto-detects the layout and maps fields accordingly.

### 7. Run the backend

```bash
uvicorn main:app --reload
```

API runs at `http://localhost:8000`  
Docs at `http://localhost:8000/docs`

---

## Swapping Models / API Keys

All configuration lives in one file: **`config.py`**  
And all secrets live in one file: **`.env`**

To swap the LLM model → change `OPENROUTER_MODEL` in `.env`  
To swap the embedding model → change `EMBEDDING_MODEL` in `.env`  
To swap the API provider → change the base URL in `.env`

See `.env.example` for all available options.

---

## API Endpoints

| Method | Endpoint      | Description                        |
|--------|---------------|-----------------------------------|
| POST   | `/chat`        | Send a message, get a response     |
| GET    | `/chat/{session_id}` | Get chat history for a session |
| DELETE | `/chat/{session_id}` | Clear a session                |
| GET    | `/health`      | Health check                       |

---

## Data Sources for Ingestion

| Act                  | Recommended Source                        |
|----------------------|-------------------------------------------|
| IPC / BNS sections   | [Hugging Face datasets](https://huggingface.co) / eCourts |
| CrPC / BNSS          | [India Code](https://indiacode.nic.in)   |
| CPC                  | India Code (scraped)                      |
| DV Act, Consumer Act | [LII of India](https://liiofindia.org)   |

CSV format expected: `act, section, title, text`  
JSON format: see **Step 6** above for all supported layouts.

---

## Guardrails

The following query types are **rejected before any processing:**

- Queries asking how to hide, destroy, or fabricate evidence
- Queries about bribing or influencing judicial officers
- Queries about creating fake documents or FIRs
- Any query containing explicit harmful intent keywords

Every response includes a mandatory legal disclaimer regardless of what the LLM returns.

---

## Roadmap

- [x] Core RAG pipeline (retrieve → prompt → respond)
- [x] Session history (last N turns)
- [x] Guardrails + disclaimer
- [x] JSON ingestion support (QA datasets + case-law datasets)
- [ ] PDF document analyzer (upload FIR / legal notice)
- [ ] Hindi language support
- [ ] Hybrid search (vector + BM25)
- [ ] Case law references (separate ChromaDB collection)
- [ ] React frontend

---

## Disclaimer

> ⚠️ This tool provides AI-generated legal **information** based on retrieved statutes.  
> It is **not legal advice**. Laws vary by jurisdiction and change over time.  
> Always verify with [indiacode.nic.in](https://indiacode.nic.in) or consult a licensed advocate before taking legal action.
