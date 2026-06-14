import os

from llm.base import LLMProvider
from llm.ollama import OllamaProvider
from llm.gemini import GeminiProvider
from settings.runtime import get_provider_settings

def get_llm_provider(name: str | None = None) -> LLMProvider:
    runtime = get_provider_settings()
    
    provider = (
        name 
        or runtime.get("provider")
        or os.getenv("LLM_PROVIDER", "ollama")
    ).lower()

    if provider == "ollama":
        return OllamaProvider(
            base_url=runtime.get("base_url"), 
            model=runtime.get("model"),
        )

    if provider in ("gemini", "google"):
        return GeminiProvider(
            api_key=runtime.get("api_key"),
            model=runtime.get("model"),
        )

    # later:
    # if provider == "openai": return OpenAIProvider()
    # if provider == "anthropic": return AnthropicProvider()

    raise ValueError(f"Unsupported LLM provider: {provider}")