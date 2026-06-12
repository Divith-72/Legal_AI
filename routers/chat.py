# ─────────────────────────────────────────────────────────────────
# routers/chat.py — The /chat endpoint
#
# This is where the full RAG pipeline runs, in order:
#   1. Guardrails check
#   2. Session setup
#   3. Retrieve law sections from ChromaDB (embedding handled internally)
#   4. Fetch conversation history from DB
#   5. Build the prompt
#   6. Call the LLM
#   7. Save the exchange to DB
#   8. Return the response
# ─────────────────────────────────────────────────────────────────

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from ulid import ULID

from models.schemas import ChatRequest, ChatResponse
from database.postgres import (
    get_db,
    create_session,
    save_message,
    get_history,
    session_exists,
)
from services.guardrails import is_safe_query
from services.retriever import retrieve_sections
from services.prompt_builder import build_messages
from services.llm import call_llm
from config import settings


router = APIRouter(prefix="/chat", tags=["Chat"])

# ── Disclaimer appended to every single response ──────────────────
DISCLAIMER = (
    "⚠️ This is AI-generated legal information based on retrieved statutes. "
    "Laws vary by jurisdiction and change over time. "
    "Always verify with indiacode.nic.in or consult a licensed advocate before legal action."
)


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest, db: AsyncSession = Depends(get_db)):
    """
    Main chat endpoint. Runs the full RAG pipeline and returns an answer.
    """

    # ── Step 1: Guardrails ─────────────────────────────────────────
    is_safe, rejection_message = is_safe_query(request.message)
    if not is_safe:
        raise HTTPException(status_code=400, detail=rejection_message)

    # ── Step 2: Session setup ──────────────────────────────────────
    session_id = request.session_id or str(ULID())

    if not await session_exists(db, session_id):
        await create_session(db, session_id)

    # ── Step 3: Retrieve relevant law sections ─────────────────────
    sections = await retrieve_sections(request.message)

    # ── Step 4: Fetch conversation history ─────────────────────────
    history = await get_history(db, session_id, limit=settings.MAX_HISTORY_TURNS)

    # ── Step 5: Build the prompt ───────────────────────────────────
    messages = build_messages(
        user_query=request.message,
        retrieved_sections=sections,
        history=history,
    )

    # ── Step 6: Call the LLM ───────────────────────────────────────
    try:
        answer = await call_llm(messages)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))

    # ── Step 7: Save exchange to DB ───────────────────────────────
    await save_message(db, session_id, role="user", content=request.message)
    await save_message(db, session_id, role="assistant", content=answer)

    # ── Step 8: Return response ────────────────────────────────────
    return ChatResponse(
        session_id=session_id,
        answer=answer,
        sources=[
            {
                "act": s.act,
                "section": s.section,
                "title": s.title,
                "relevance": s.relevance_score,
            }
            for s in sections
        ],
        disclaimer=DISCLAIMER,
    )


@router.get("/{session_id}")
async def get_session_history(session_id: str, db: AsyncSession = Depends(get_db)):
    """Return the full conversation history for a session."""
    if not await session_exists(db, session_id):
        raise HTTPException(status_code=404, detail="Session not found")

    # Fetch all messages (no limit for history view)
    history = await get_history(db, session_id, limit=100)
    return {"session_id": session_id, "messages": history}


@router.delete("/{session_id}")
async def clear_session(session_id: str, db: AsyncSession = Depends(get_db)):
    """Delete all messages for a session."""
    from sqlalchemy import delete
    from database.postgres import MessageRecord

    await db.execute(
        delete(MessageRecord).where(MessageRecord.session_id == session_id)
    )
    await db.commit()
    return {"detail": "Session cleared"}
