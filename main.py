# ─────────────────────────────────────────────────────────────────
# main.py — FastAPI application entry point
#
# Run with: uvicorn main:app --reload
# API docs:  http://localhost:8000/docs
# ─────────────────────────────────────────────────────────────────

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from config import settings
from database.postgres import init_db
from models.schemas import HealthResponse
from routers import chat


# ── Startup / shutdown events ──────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    # On startup: create PostgreSQL tables if they don't exist
    await init_db()
    print(f"[OK] Database ready")
    print(f"[OK] Using LLM model: {settings.OPENROUTER_MODEL}")
    print(f"[OK] Embeddings: ChromaDB built-in (all-MiniLM-L6-v2)")
    yield
    # On shutdown: nothing needed (connections close automatically)


# ── App setup ──────────────────────────────────────────────────────

app = FastAPI(
    title="LegalAI India",
    description="RAG-based legal information assistant for Indian law",
    version="1.0.0",
    lifespan=lifespan,
)

# Allow React frontend to call this API
# In production: replace "*" with your actual frontend URL
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.ENVIRONMENT == "development" else ["https://yourdomain.com"],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)


# ── Routes ─────────────────────────────────────────────────────────

app.include_router(chat.router)


@app.get("/health", response_model=HealthResponse)
async def health():
    """Quick check that the API is running and shows current config."""
    return HealthResponse(
        status="ok",
        environment=settings.ENVIRONMENT,
        model=settings.OPENROUTER_MODEL,
    )
