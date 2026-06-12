# ─────────────────────────────────────────────────────────────────
# models/schemas.py — Request and response shapes for the API
# ─────────────────────────────────────────────────────────────────

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


# ── Incoming request from the frontend ───────────────────────────

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=3, max_length=1000)
    session_id: Optional[str] = None   # if None, backend creates a new session


# ── A single message in a conversation ───────────────────────────

class Message(BaseModel):
    role: str               # "user" or "assistant"
    content: str
    created_at: datetime


# ── What we send back to the frontend ────────────────────────────

class ChatResponse(BaseModel):
    session_id: str
    answer: str
    sources: list[dict]     # list of retrieved law sections shown to user
    disclaimer: str


# ── What we store per retrieved law section ───────────────────────

class LawSection(BaseModel):
    act: str                # e.g. "IPC"
    section: str            # e.g. "498A"
    title: str              # e.g. "Cruelty by husband or his relatives"
    text: str               # the actual section text
    relevance_score: float  # ChromaDB distance score


# ── Health check response ─────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str
    environment: str
    model: str
