from collections.abc import AsyncIterator
import json
import os

import httpx

from llm.base import (
    ChatMessage,
    ChatOptions,
    ChatResponse,
    LLMProvider,
    LLMTimings,
    StreamChunk,
)

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"


def _timing_from_gemini(data: dict) -> LLMTimings:
    usage = data.get("usageMetadata") or {}
    return LLMTimings(
        prompt_tokens=usage.get("promptTokenCount"),
        output_tokens=usage.get("candidatesTokenCount"),
    )


def _extract_text(data: dict) -> str:
    if "error" in data:
        err = data["error"]
        raise RuntimeError(f"Gemini API error: {err.get('message', err)}")

    if data.get("promptFeedback", {}).get("blockReason"):
        reason = data["promptFeedback"]["blockReason"]
        raise RuntimeError(f"Gemini blocked the prompt: {reason}")

    candidates = data.get("candidates") or []
    if not candidates:
        raise RuntimeError(f"Gemini returned no candidates: {data}")

    candidate = candidates[0]
    content = candidate.get("content") or {}
    parts = content.get("parts") or []

    text = "".join(part.get("text", "") for part in parts if "text" in part)
    if text:
        return text

    finish_reason = candidate.get("finishReason", "unknown")
    raise RuntimeError(
        f"Gemini returned empty content (finishReason={finish_reason}). "
        f"Raw candidate: {candidate}"
    )


def _extract_delta(data: dict) -> str:
    """Extract incremental text from a streaming chunk without raising."""
    candidates = data.get("candidates") or []
    if not candidates:
        return ""

    content = candidates[0].get("content") or {}
    parts = content.get("parts") or []
    return "".join(part.get("text", "") for part in parts if "text" in part)


class GeminiProvider(LLMProvider):
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout_seconds: int | None = None,
    ) -> None:
        self.api_key = (
            api_key
            or os.getenv("GEMINI_API_KEY")
            or os.getenv("GOOGLE_API_KEY")
        )
        self.model = model or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        self.timeout = timeout_seconds or int(
            os.getenv("GEMINI_TIMEOUT_SECONDS", "300")
        )

        if not self.api_key:
            raise ValueError(
                "Gemini API key is required. Set GEMINI_API_KEY or GOOGLE_API_KEY."
            )

    def _headers(self) -> dict[str, str]:
        return {
            "x-goog-api-key": self.api_key,
            "Content-Type": "application/json",
        }

    def _build_payload(
        self,
        messages: list[ChatMessage],
        options: ChatOptions | None,
    ) -> dict:
        opts = options or ChatOptions()
        system_parts: list[str] = []
        contents: list[dict] = []

        for message in messages:
            if message.role == "system":
                system_parts.append(message.content)
                continue

            role = "model" if message.role == "assistant" else message.role
            contents.append({"role": role, "parts": [{"text": message.content}]})

        payload: dict = {
            "contents": contents,
            "generationConfig": {
                "temperature": opts.temperature,
                "maxOutputTokens": opts.max_tokens,
                **opts.extra,
            },
        }

        if system_parts:
            payload["systemInstruction"] = {
                "parts": [{"text": "\n\n".join(system_parts)}],
            }

        return payload

    def _chat_url(self, stream: bool) -> str:
        action = "streamGenerateContent" if stream else "generateContent"
        url = f"{GEMINI_API_BASE}/models/{self.model}:{action}"
        if stream:
            return f"{url}?alt=sse"
        return url

    async def chat(
        self,
        messages: list[ChatMessage],
        options: ChatOptions | None = None,
    ) -> ChatResponse:
        payload = self._build_payload(messages, options)

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self._chat_url(stream=False),
                    headers=self._headers(),
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
        except httpx.TimeoutException as error:
            raise RuntimeError(
                "Gemini timed out while generating the review. Reduce the repository "
                "context size, use a smaller model."
            ) from error
        except httpx.HTTPError as error:
            raise RuntimeError(f"Gemini API error: {error}") from error

        content = _extract_text(data)
        return ChatResponse(
            content=content,
            timing=_timing_from_gemini(data),
            raw=data,
        )

    async def stream(
        self,
        messages: list[ChatMessage],
        options: ChatOptions | None = None,
    ) -> AsyncIterator[StreamChunk]:
        payload = self._build_payload(messages, options)

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                async with client.stream(
                    "POST",
                    self._chat_url(stream=True),
                    headers=self._headers(),
                    json=payload,
                ) as response:
                    response.raise_for_status()

                    async for line in response.aiter_lines():
                        if not line.startswith("data:"):
                            continue

                        raw = line[len("data:") :].strip()
                        if not raw or raw == "[DONE]":
                            continue

                        data = json.loads(raw)
                        delta = _extract_delta(data)
                        done = bool(data.get("usageMetadata"))

                        yield StreamChunk(
                            delta=delta,
                            done=done,
                            timing=_timing_from_gemini(data) if done else None,
                            raw=data,
                        )
        except httpx.TimeoutException as error:
            raise RuntimeError(
                "Gemini timed out while generating the review. Reduce the repository "
                "context size, use a smaller model, or increase GEMINI_TIMEOUT_SECONDS."
            ) from error
        except httpx.HTTPError as error:
            raise RuntimeError(f"Gemini API error: {error}") from error
