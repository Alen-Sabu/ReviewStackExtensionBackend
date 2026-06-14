from collections.abc import AsyncIterator

from dotenv import load_dotenv
from llm.base import ChatOptions, LLMTimings
from llm.factory import get_llm_provider
from parsers.review_parser import extract_suggested_code
from prompts import build_llm_messages

load_dotenv()


def _to_ollama_timing(timing: LLMTimings) -> dict:
    return {
        "total_ms": timing.total_ms,
        "load_ms": timing.load_ms,
        "prompt_eval_ms": timing.prompt_eval_ms,
        "eval_ms": timing.eval_ms,
        "prompt_tokens": timing.prompt_tokens,
        "output_tokens": timing.output_tokens,
    }


def _needs_clarification(content: str) -> bool:
    lines = content.strip().splitlines()
    last_line = lines[-1] if lines else ""
    return last_line.strip().endswith("?")


def _build_review_metadata(content: str, timing: LLMTimings | None = None) -> dict:
    metadata = {
        "message": content,
        "needs_clarification": _needs_clarification(content),
        **extract_suggested_code(content),
    }
    if timing is not None:
        metadata["ollama_timing"] = _to_ollama_timing(timing)
    return metadata


async def run_review(
    conversation: list[dict],
    repo_context: str,
    function_code: str,
    file_path: str,
    language: str,
    user_reply: str | None = None,
) -> dict:
    llm_messages = build_llm_messages(
        conversation, repo_context, function_code, file_path, language, user_reply
    )
    provider = get_llm_provider()
    result = await provider.chat(
        llm_messages,
        options=ChatOptions(temperature=0.2, max_tokens=2048),
    )
    return _build_review_metadata(result.content, result.timing)


async def run_review_stream(
    conversation: list[dict],
    repo_context: str,
    function_code: str,
    file_path: str,
    language: str,
    user_reply: str | None = None,
) -> AsyncIterator[dict]:
    """Yield SSE-friendly dicts with delta chunks and a final done payload."""
    llm_messages = build_llm_messages(
        conversation, repo_context, function_code, file_path, language, user_reply
    )
    provider = get_llm_provider()
    full_text: list[str] = []

    async for chunk in provider.stream(
        llm_messages,
        options=ChatOptions(temperature=0.2, max_tokens=2048),
    ):
        if chunk.delta:
            full_text.append(chunk.delta)

        payload: dict = {
            "delta": chunk.delta,
            "done": chunk.done,
        }

        if chunk.done:
            content = "".join(full_text)
            metadata = _build_review_metadata(content, chunk.timing)
            payload.update(metadata)
            payload.pop("message", None)

        yield payload
