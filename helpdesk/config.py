"""Central configuration, read from environment variables (see .env.example)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent


def _bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    google_api_key: str = os.getenv("GOOGLE_API_KEY", "")

    # Models (change these if Google renames or retires a model)
    llm_model: str = os.getenv("LLM_MODEL", "gemini-3.1-flash-lite")
    guard_model: str = os.getenv("GUARD_MODEL", "gemini-3.1-flash-lite")
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "gemini-embedding-001")
    embedding_dim: int = int(os.getenv("EMBEDDING_DIM", "768"))
    stt_model: str = os.getenv("STT_MODEL", "gemini-3.1-flash-lite")
    tts_model: str = os.getenv("TTS_MODEL", "")
    tts_voice: str = os.getenv("TTS_VOICE", "Kore")
    llm_timeout_s: float = float(os.getenv("LLM_TIMEOUT_S", "30"))
    # Tried in order if a model is overloaded (503), rate-limited (429) or retired (404).
    llm_fallback_models: tuple[str, ...] = tuple(
        m.strip() for m in os.getenv("LLM_FALLBACK_MODELS", "gemini-3.5-flash-lite,gemini-3.5-flash").split(",") if m.strip()
    )
    guard_fallback_models: tuple[str, ...] = tuple(
        m.strip() for m in os.getenv("GUARD_FALLBACK_MODELS", "gemini-3.5-flash-lite").split(",") if m.strip()
    )

    # "gemini" in normal use; "fake" gives deterministic offline embeddings for tests
    embeddings_provider: str = os.getenv("EMBEDDINGS_PROVIDER", "gemini")

    # Postgres. The API connects as the least-privilege role; ingest uses the admin role.
    database_url: str = os.getenv(
        "DATABASE_URL", "postgresql://mcp_reader:mcp_reader_pw@localhost:5432/helpdesk"
    )
    admin_database_url: str = os.getenv(
        "ADMIN_DATABASE_URL", "postgresql://helpdesk:helpdesk_pw@localhost:5432/helpdesk"
    )

    # MCP server
    mcp_url: str = os.getenv("MCP_URL", "http://localhost:8001/mcp")
    mcp_host: str = os.getenv("MCP_HOST", "127.0.0.1")
    mcp_port: int = int(os.getenv("MCP_PORT", "8001"))

    # RAG
    docs_dir: Path = Path(os.getenv("DOCS_DIR", str(ROOT / "docs" / "policies")))
    rag_top_k: int = int(os.getenv("RAG_TOP_K", "4"))
    rag_min_score: float = float(os.getenv("RAG_MIN_SCORE", "0.45"))

    # Guardrails
    use_llm_guard: bool = _bool("USE_LLM_GUARD", True)


settings = Settings()
