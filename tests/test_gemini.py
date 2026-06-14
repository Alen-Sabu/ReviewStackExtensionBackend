# test_gemini.py 
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_ROOT))


import asyncio
from dotenv import load_dotenv
from llm import get_llm_provider, ChatMessage, ChatOptions
import json


load_dotenv(BACKEND_ROOT / ".env")

async def main():
    provider = get_llm_provider()
    result = await provider.chat(
        [
            ChatMessage(role="user", content="Say OK in one word."),
        ],
        options=ChatOptions(max_tokens=256),
    )
    print(json.dumps(result.raw, indent=2))
    print(result.content)

if __name__ == "__main__":
    asyncio.run(main())