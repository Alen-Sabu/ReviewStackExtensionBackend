import httpx
from sqlalchemy.orm import Session

from core.config import GEMINI_MODEL, OLLAMA_BASE_URL, OLLAMA_MODEL
from schemas.provider import ProviderTestRequest
from services import provider_config as provider_config_service

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta"


def _default_model(provider: str) -> str:
    if provider in ("google", "gemini"):
        return GEMINI_MODEL
    if provider == "ollama":
        return OLLAMA_MODEL
    return ""


async def test_provider(
    req: ProviderTestRequest,
    *,
    user_id: int | None = None,
    db: Session | None = None,
) -> dict:
    saved: dict = {}
    if user_id is not None and db is not None:
        saved = provider_config_service.get_for_user(db, user_id) or {}

    provider = (
        req.provider or saved.get("provider") or "ollama"
    ).lower()
    model = req.model or saved.get("model") or _default_model(provider)
    api_key = req.api_key or saved.get("api_key")
    base_url = (
        req.base_url or saved.get("base_url") or OLLAMA_BASE_URL
    ).rstrip("/")

    def fail(message: str) -> dict:
        return {"ok": False, "error": message}

    def error_from(exc: Exception) -> str:
        if isinstance(exc, httpx.ConnectError):
            return "Could not reach the server. Make sure it is running."
        if isinstance(exc, httpx.TimeoutException):
            return "Connection timed out. Try again."

        if isinstance(exc, httpx.HTTPStatusError):
            status = exc.response.status_code
            if provider in ("google", "gemini"):
                try:
                    msg = exc.response.json().get("error", {}).get("message")
                    if msg:
                        return msg
                except Exception:
                    pass

            return {
                400: "Invalid API key or model name.",
                401: "Invalid API key.",
                404: "Model not found. Check the model name.",
                429: "Rate limit exceeded. Try again later.",
            }.get(status, "Connection failed. Check your settings.")

        return "Connection test failed. Please try again."

    try:
        if provider == "ollama":
            async with httpx.AsyncClient(timeout=10) as client:
                (await client.get(f"{base_url}/api/tags")).raise_for_status()

        elif provider in ("google", "gemini"):
            if not api_key:
                return fail("API key is required.")
            async with httpx.AsyncClient(timeout=15) as client:
                (
                    await client.post(
                        f"{GEMINI_URL}/models/{model}:generateContent",
                        headers={
                            "x-goog-api-key": api_key,
                            "Content-Type": "application/json",
                        },
                        json={
                            "contents": [
                                {"role": "user", "parts": [{"text": "Say OK"}]}
                            ]
                        },
                    )
                ).raise_for_status()

        else:
            return fail("This provider is not supported yet.")

        return {"ok": True}

    except Exception as exc:
        return fail(error_from(exc))
