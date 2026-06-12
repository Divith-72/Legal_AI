# ─────────────────────────────────────────────────────────────────
# config.py — ALL application settings live here
#
# To swap a model, API key, or URL:
#   1. Edit your .env file
#   2. That's it — no code changes needed anywhere else
# ─────────────────────────────────────────────────────────────────

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # ── LLM Settings ──────────────────────────────────────────────
    # Change OPENROUTER_MODEL in .env to swap the language model
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    OPENROUTER_MODEL: str = "openai/gpt-oss-120b:free"

    # ── ChromaDB Settings ─────────────────────────────────────────
    # ChromaDB uses its built-in embedding function (all-MiniLM-L6-v2)
    # No external embedding service needed
    CHROMA_PERSIST_PATH: str = "./chroma_data"
    CHROMA_COLLECTION_NAME: str = "indian_law"

    # ── PostgreSQL Settings ───────────────────────────────────────
    POSTGRES_URL: str = "sqlite:///./legalai.db"  # Override with postgresql://... in .env for production

    # ── RAG Behaviour ─────────────────────────────────────────────
    # MAX_HISTORY_TURNS: how many past user+assistant pairs to send to LLM
    # Keep this low — each extra turn costs tokens on every request
    MAX_HISTORY_TURNS: int = 3

    # TOP_K_RESULTS: how many law sections ChromaDB returns per query
    # Higher = more context but also more tokens in the prompt
    TOP_K_RESULTS: int = 5

    # ── App Settings ──────────────────────────────────────────────
    ENVIRONMENT: str = "development"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


# Single instance used across the entire app
# Import like: from config import settings
settings = Settings()
