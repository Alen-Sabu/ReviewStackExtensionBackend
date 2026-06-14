import json 
import os 
from collections.abc import AsyncIterator 

import httpx 

from llm.base import ChatMessage, ChatOptions, ChatResponse, LLMTimings, StreamChunk, LLMProvider 

def _ns_to_ms(value: int | None) -> int | None:
    return round(value / 1_000_000) if value is not None else None 

def _timing_from_ollama(data: dict) -> LLMTimings:
    return LLMTimings(
        total_ms=_ns_to_ms(data.get("total_duration")),
        load_ms=_ns_to_ms(data.get("load_duration")),
        prompt_eval_ms=_ns_to_ms(data.get("prompt_eval_duration")),
        eval_ms=_ns_to_ms(data.get("eval_duration")),
        prompt_tokens=data.get("prompt_eval_count"),
        output_tokens=data.get("eval_count"),
    )

class OllamaProvider(LLMProvider):
    def __init__(
        self, 
        base_url: str | None = None, 
        model: str | None = None, 
        timeout_seconds: int | None = None, 
    ) -> None: 
        self.base_url = base_url or os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
        self.model = model or os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b")
        self.timeout = timeout_seconds or int(os.getenv("OLLAMA_TIMEOUT_SECONDS", "300"))

    def build_payload(self, messages: list[ChatMessage], options: ChatOptions, stream: bool) -> dict:
        opts = options or ChatOptions() 
        return {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "stream": stream,
            "options": {
                "temperature": opts.temperature,
                "num_predict": opts.max_tokens,
                **opts.extra,
            },
        }

    async def chat(
        self, 
        messages: list[ChatMessage],  
        options: ChatOptions | None = None,
    ) -> ChatResponse: 
        payload = self.build_payload(messages, options, stream=False)

        try: 
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(f"{self.base_url}/api/chat", json=payload)
                response.raise_for_status() 
                data = response.json() 
        except httpx.TimeoutException as error:
            raise RuntimeError("Ollama timed out while generating the review. Reduce the repository context size, use a smaller model, or increase OLLAMA_TIMEOUT_SECONDS.") from error
        except httpx.HTTPError as error:
            raise RuntimeError(f"Ollama API error: {error}") from error

        
        try: 
            content = data["message"]["content"]
        except (KeyError, TypeError) as error:
            raise RuntimeError("Unexpected response format from Ollama chat API.") from error

        timing = _timing_from_ollama(data)
        return ChatResponse(content=content, timing=timing, raw=data)

    async def stream(
        self, 
        messages: list[ChatMessage],  
        options: ChatOptions | None = None,
    ) -> AsyncIterator[StreamChunk]: 
        payload = self.build_payload(messages, options, stream=True)

        try: 
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                async with client.stream("POST", f"{self.base_url}/api/chat", json=payload) as response:
                    response.raise_for_status()

                    async for line in response.aiter_lines():
                        if not line.strip():
                            continue

                        data = json.loads(line)
                        delta = data.get("message", {}).get("content", "") or ""
                        done = data.get("done", False) 

                        yield StreamChunk(
                            delta=delta,
                            done=done,
                            timing=_timing_from_ollama(data) if done else None,
                            raw=data,
                        )

        except httpx.TimeoutException as error:
            raise RuntimeError("Ollama timed out while generating the review. Reduce the repository context size, use a smaller model, or increase OLLAMA_TIMEOUT_SECONDS.") from error
        except httpx.HTTPError as error:
            raise RuntimeError(f"Ollama API error: {error}") from error
                    
