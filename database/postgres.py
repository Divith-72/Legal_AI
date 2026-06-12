# ─────────────────────────────────────────────────────────────────
# database/postgres.py — PostgreSQL connection and all DB queries
#
# Tables created automatically on startup:
#   - sessions     : one row per chat session
#   - messages     : all user + assistant messages
# ─────────────────────────────────────────────────────────────────

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy import Column, String, Text, DateTime, Integer, func
from datetime import datetime
from config import settings


# ── Engine setup ─────────────────────────────────────────────────
# Supports two backends:
#   - PostgreSQL (production): POSTGRES_URL = postgresql://...
#   - SQLite (dev / no-install): POSTGRES_URL = sqlite:///./legalai.db

if settings.POSTGRES_URL.startswith("sqlite"):
    # SQLite via aiosqlite — zero setup, file on disk
    ASYNC_DB_URL = settings.POSTGRES_URL.replace("sqlite:///", "sqlite+aiosqlite:///")
else:
    # PostgreSQL via asyncpg
    ASYNC_DB_URL = settings.POSTGRES_URL.replace("postgresql://", "postgresql+asyncpg://")

engine = create_async_engine(
    ASYNC_DB_URL,
    echo=(settings.ENVIRONMENT == "development"),  # log SQL in dev only
)

AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# ── Table definitions ─────────────────────────────────────────────

class Base(DeclarativeBase):
    pass


class Session(Base):
    __tablename__ = "sessions"

    id           = Column(String, primary_key=True)
    created_at   = Column(DateTime, default=datetime.utcnow)
    message_count = Column(Integer, default=0)


class MessageRecord(Base):
    __tablename__ = "messages"

    id           = Column(Integer, primary_key=True, autoincrement=True)
    session_id   = Column(String, nullable=False, index=True)
    role         = Column(String, nullable=False)   # "user" or "assistant"
    content      = Column(Text, nullable=False)
    created_at   = Column(DateTime, default=datetime.utcnow)


# ── Create tables on startup ──────────────────────────────────────

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


# ── DB dependency for FastAPI routes ──────────────────────────────

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


# ── Query helpers ─────────────────────────────────────────────────

async def create_session(db: AsyncSession, session_id: str):
    """Create a new chat session record."""
    new_session = Session(id=session_id)
    db.add(new_session)
    await db.commit()


async def save_message(db: AsyncSession, session_id: str, role: str, content: str):
    """Save a single message (user or assistant) to the DB."""
    msg = MessageRecord(session_id=session_id, role=role, content=content)
    db.add(msg)
    await db.commit()


async def get_history(db: AsyncSession, session_id: str, limit: int) -> list[dict]:
    """
    Fetch the last N user+assistant pairs for a session.
    Returns a list of {"role": ..., "content": ...} dicts
    ready to be inserted into the LLM prompt.
    """
    from sqlalchemy import select, desc

    # Fetch last (limit * 2) messages — each turn = 1 user + 1 assistant
    result = await db.execute(
        select(MessageRecord)
        .where(MessageRecord.session_id == session_id)
        .order_by(desc(MessageRecord.created_at))
        .limit(limit * 2)
    )
    rows = result.scalars().all()

    # Reverse so oldest message comes first (correct order for LLM)
    rows = list(reversed(rows))

    return [{"role": row.role, "content": row.content} for row in rows]


async def session_exists(db: AsyncSession, session_id: str) -> bool:
    """Check if a session already exists."""
    from sqlalchemy import select
    result = await db.execute(
        select(Session).where(Session.id == session_id)
    )
    return result.scalar_one_or_none() is not None
