from fastapi import HTTPException
from sqlalchemy.orm import Session

from llm.base import LLMProvider
from llm.gemini import GeminiProvider
from llm.ollama import OllamaProvider
from services import provider_config as provider_config_service


def get_llm_provider_for_user(user_id: int, db: Session) -> LLMProvider:
    settings = provider_config_service.get_for_user(db, user_id)
    if settings is None:
        raise HTTPException(
            status_code=400,
            detail="Provider settings not configured. Save settings first.",
        )

    provider = (settings.get("provider") or "").lower()
    if not provider:
        raise HTTPException(status_code=400, detail="Provider is required")

    if provider == "ollama":
        return OllamaProvider(
            base_url=settings.get("base_url"),
            model=settings.get("model"),
        )

    if provider in ("gemini", "google"):
        return GeminiProvider(
            api_key=settings.get("api_key"),
            model=settings.get("model"),
        )

    raise HTTPException(
        status_code=400,
        detail=f"Unsupported LLM provider: {provider}",
    )


def get_llm_provider(name: str | None = None) -> LLMProvider:
    """Env-based fallback for local scripts/tests. Prefer get_llm_provider_for_user."""
    import os

    from core.config import (
        GEMINI_API_KEY,
        GEMINI_MODEL,
        LLM_PROVIDER,
        OLLAMA_BASE_URL,
        OLLAMA_MODEL,
    )

    provider = (name or LLM_PROVIDER or "ollama").lower()

    if provider == "ollama":
        return OllamaProvider(
            base_url=os.getenv("OLLAMA_BASE_URL", OLLAMA_BASE_URL),
            model=os.getenv("OLLAMA_MODEL", OLLAMA_MODEL),
        )

    if provider in ("gemini", "google"):
        return GeminiProvider(
            api_key=os.getenv("GEMINI_API_KEY", GEMINI_API_KEY) or None,
            model=os.getenv("GEMINI_MODEL", GEMINI_MODEL),
        )

    raise ValueError(f"Unsupported LLM provider: {provider}")
