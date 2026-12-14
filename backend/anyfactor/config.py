"""Settings loaded from the environment."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

# backend/.env (package lives in backend/anyfactor/)
_BACKEND_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_BACKEND_ROOT / ".env")
load_dotenv()


def _csv(name: str, default: str) -> list[str]:
    return [part.strip() for part in os.getenv(name, default).split(",") if part.strip()]


def _first_env(*names: str) -> str:
    for name in names:
        value = os.getenv(name, "").strip()
        if value:
            return value
    return ""


# OpenAI-compatible presets. Override any of these with LLM_BASE_URL / LLM_MODEL / LLM_API_KEY.
LLM_PRESETS: dict[str, tuple[str, str]] = {
    "gemini": (
        "https://generativelanguage.googleapis.com/v1beta/openai",
        "gemini-2.5-flash",
    ),
    "openai": ("https://api.openai.com/v1", "gpt-4.1-mini"),
    "groq": ("https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"),
    "openrouter": ("https://openrouter.ai/api/v1", "google/gemini-2.5-flash"),
    "perplexity": ("https://api.perplexity.ai", "sonar"),
    "ollama": ("http://127.0.0.1:11434/v1", "llama3.2"),
}


def detect_llm_provider() -> str:
    """Pick a preset from whichever API key is present."""
    explicit = os.getenv("LLM_PROVIDER", "auto").strip().lower() or "auto"
    if explicit != "auto":
        return explicit
    if _first_env("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        return "gemini"
    if _first_env("OPENAI_API_KEY"):
        return "openai"
    if _first_env("GROQ_API_KEY"):
        return "groq"
    if _first_env("OPENROUTER_API_KEY"):
        return "openrouter"
    if _first_env("PERPLEXITY_API_KEY"):
        return "perplexity"
    if os.getenv("LLM_BASE_URL", "").strip():
        return "custom"
    return "ollama"


@dataclass(frozen=True)
class LlmEndpoint:
    provider: str
    base_url: str
    model: str
    api_key: str


def resolve_llm() -> LlmEndpoint:
    provider = detect_llm_provider()
    default_base, default_model = LLM_PRESETS.get(provider, ("", ""))
    base_url = os.getenv("LLM_BASE_URL", "").strip() or default_base
    model = os.getenv("LLM_MODEL", "").strip() or default_model
    api_key = _first_env(
        "LLM_API_KEY",
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
        "OPENAI_API_KEY",
        "GROQ_API_KEY",
        "OPENROUTER_API_KEY",
        "PERPLEXITY_API_KEY",
    )
    if provider == "ollama" and not api_key:
        api_key = "ollama"
    return LlmEndpoint(provider=provider, base_url=base_url.rstrip("/"), model=model, api_key=api_key)


@dataclass(frozen=True)
class Settings:
    extract_api_key: str
    frontend_origins: list[str]
    sec_user_agent: str
    sec_ticker_cache_ttl: int
    flask_debug: bool
    flask_host: str
    flask_port: int
    max_tickers: int
    max_filings: int
    max_feature_len: int
    extract_rate_limit: str
    default_rate_limit: str
    fetch_workers: int
    llm_workers: int
    retrieve_limit: int
    retrieve_max_chars: int
    llm: LlmEndpoint


def _load_settings() -> Settings:
    return Settings(
        extract_api_key=os.getenv("EXTRACT_API_KEY", "").strip(),
        frontend_origins=_csv("FRONTEND_ORIGINS", "http://localhost:3000"),
        sec_user_agent=os.getenv(
            "SEC_USER_AGENT",
            "AnyFactor research-tool (contact: set SEC_USER_AGENT in .env)",
        ).strip(),
        sec_ticker_cache_ttl=int(os.getenv("SEC_TICKER_CACHE_TTL", "3600")),
        flask_debug=os.getenv("FLASK_DEBUG", "0") == "1",
        flask_host=os.getenv("FLASK_HOST", "127.0.0.1"),
        flask_port=int(os.getenv("PORT") or os.getenv("FLASK_PORT", "5000")),
        max_tickers=10,
        max_filings=20,
        max_feature_len=200,
        extract_rate_limit="10 per hour",
        default_rate_limit="120 per hour",
        fetch_workers=int(os.getenv("FETCH_WORKERS", "4")),
        llm_workers=int(os.getenv("LLM_WORKERS", "2")),
        retrieve_limit=int(os.getenv("RETRIEVE_LIMIT", "5")),
        retrieve_max_chars=int(os.getenv("RETRIEVE_MAX_CHARS", "14000")),
        llm=resolve_llm(),
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return _load_settings()
