# 🚀 Backend Setup & Data Ingestion Guide

Welcome to the LegalAI backend! This guide will help you set up the backend locally, ingest the law datasets into your local vector database, and run the API server.

---

## 1. Prerequisites & Environment Setup

Before starting, ensure you have Python 3.9+ installed and your virtual environment activated.

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
2. **Environment Variables:**
   Create a `.env` file in the root directory (if you haven't already). It should contain your OpenRouter API key:
   ```env
   OPENROUTER_API_KEY="your-api-key-here"
   ```

---

## 2. One-Time Data Ingestion

The AI relies on a local vector database (`ChromaDB`) to search for relevant laws. Because this database is large, it is ignored by Git. **You must build it locally the first time you clone this repository.**

Run the following commands sequentially in your terminal to ingest all the current datasets into your local database:

```bash
# 1. Clear any old data and ingest CrPC
python -u ingest.py --file "data/crpc_qa.json" --format json --act CRPC --clear

# 2. Ingest IPC (CSV format)
python -u ingest.py --file "data/ipc.csv" --format csv

# 3. Ingest IPC QA
python -u ingest.py --file "data/ipc_qa.json" --format json --act IPC

# 4. Ingest Constitution QA
python -u ingest.py --file "data/constitution_qa.json" --format json --act CONSTITUTION

# 5. Ingest Case Law (This one is 10k records and takes ~10 minutes)
python -u ingest.py --file "data/IndicLegalQA Dataset_10K.json" --format json --act CASE_LAW
```

*Note: You will see progress logs in your terminal. Wait for each command to finish before running the next.*

---

## 3. How to Ingest NEW Data Later

If you or a teammate add a brand new CSV or JSON file to the `data/` folder in the future, you **do not** need to re-run everything. You just run an append command for that specific file.

**For a new CSV file:**
```bash
python -u ingest.py --file "data/new_laws.csv" --format csv
```

**For a new JSON file:**
*(Requires an `--act` tag so the AI knows what law it belongs to)*
```bash
python -u ingest.py --file "data/new_laws.json" --format json --act "NEW_LAW_NAME"
```

> **⚠️ Important:** Whenever you ingest new data, you **must restart the Uvicorn backend server** so it loads the fresh database into memory!

---

## 4. Running the Backend Server

Once your database is populated, you can start the API server:

```bash
python -m uvicorn main:app --reload
```

- **Base API URL:** `http://localhost:8000`
- **Interactive Swagger Docs:** `http://localhost:8000/docs` (Use this to easily test endpoints!)

### Testing via Terminal
If you want to quickly test the AI's logic without a frontend, open a second terminal window and run our built-in test script:
```bash
python cli.py
```
This will launch an interactive chat where you can ask legal questions and see exactly which laws the AI retrieved.
