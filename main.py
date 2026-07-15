import json
import time

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from agent import run_review, run_review_stream
from indexer import index_repository
from models import FeedbackRequest, IndexRequest, ProviderSettingsRequest, ProviderTestRequest, ReviewRequest
from retrieval import select_context_for_review
from settings.runtime import set_provider_settings
from settings.test import test_provider as run_provider_test
from db.session import get_db
from routers.auth import router as auth_router

load_dotenv()

app = FastAPI(title="ReviewStack Backend API", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
    
repo_cache: dict[str, dict[str, str]] = {}


def _build_selection(req: ReviewRequest, indexed: dict[str, str] | None) -> dict:
    if req.conversation:
        return {
            "context": "",
            "retrieved_context": [],
            "context_limit_hit": False,
            "candidates_considered": 0,
        }

    if indexed:
        return select_context_for_review(
            indexed=indexed,
            repo_path=req.repo_path,
            file_path=req.file_path,
            function_code=req.function_code,
            language=req.language,
            max_chars=30000,
        )

    return {
        "context": "",
        "retrieved_context": [],
        "context_limit_hit": False,
        "candidates_considered": 0,
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.post("/index")
def index(req: IndexRequest):
    """Called once when the VS Code extension activates."""
    indexed = index_repository(req.repo_path)
    repo_cache[req.repo_path] = indexed

    return {
        "status": "indexed",
        "file_count": len(indexed),
    }


@app.post("/review")
async def review(req: ReviewRequest):
    request_start = time.perf_counter()
    selection = _build_selection(req, repo_cache.get(req.repo_path))

    try:
        after_retrieval = time.perf_counter()

        result = await run_review(
            conversation=req.conversation,
            repo_context=selection["context"],
            function_code=req.function_code,
            file_path=req.file_path,
            language=req.language,
            user_reply=req.user_reply,
        )

        after_ollama = time.perf_counter()

    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    timing = {
        "retrieval_ms": round((after_retrieval - request_start) * 1000),
        "ollama_call_ms": round((after_ollama - after_retrieval) * 1000),
        "backend_total_ms": round((after_ollama - request_start) * 1000),
    }

    print(
        f"[timing][backend] file={req.file_path} "
        f"retrieval={timing['retrieval_ms']}ms "
        f"ollama_call={timing['ollama_call_ms']}ms "
        f"total={timing['backend_total_ms']}ms"
    )

    return {**result, **selection, "timing": timing}


@app.post("/review/stream")
async def review_stream(req: ReviewRequest):
    request_start = time.perf_counter()
    selection = _build_selection(req, repo_cache.get(req.repo_path))
    after_retrieval = time.perf_counter()

    async def event_generator():
        try:
            async for chunk in run_review_stream(
                conversation=req.conversation,
                repo_context=selection["context"],
                function_code=req.function_code,
                file_path=req.file_path,
                language=req.language,
                user_reply=req.user_reply,
            ):
                if chunk.get("done"):
                    after_ollama = time.perf_counter()
                    chunk["retrieved_context"] = selection.get("retrieved_context", [])
                    chunk["context_limit_hit"] = selection.get(
                        "context_limit_hit", False
                    )
                    chunk["candidates_considered"] = selection.get(
                        "candidates_considered", 0
                    )
                    chunk["timing"] = {
                        "retrieval_ms": round((after_retrieval - request_start) * 1000),
                        "ollama_call_ms": round(
                            (after_ollama - after_retrieval) * 1000
                        ),
                        "backend_total_ms": round(
                            (after_ollama - request_start) * 1000
                        ),
                    }

                yield f"data: {json.dumps(chunk)}\n\n"

        except RuntimeError as error:
            yield f"data: {json.dumps({'error': str(error), 'done': True})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


@app.post("/settings/provider")
def set_provider(req: ProviderSettingsRequest):
    """Set the LLM provider for the backend."""
    if not req.provider:
        raise HTTPException(status_code=400, detail="Provider is required")

    settings = set_provider_settings(
        provider=req.provider,
        model=req.model,
        api_key=req.api_key,
        base_url=req.base_url,
    )

    return {
        "status": "ok",
        "provider": settings.get("provider"),
        "model": settings.get("model"),
        "base_url": settings.get("base_url"),
    }


@app.post("/settings/test")
async def test_provider_endpoint(req: ProviderTestRequest):
    """Test the LLM provider connection."""
    return await run_provider_test(req)


@app.post("/feedback")
def feedback(req: FeedbackRequest):
    """Store review feedback (thumbs up/down) for analytics and tuning."""
    print(
        f"[feedback] repo={req.repo_path} message={req.message_id} "
        f"value={req.value} file={req.file_path or 'n/a'}"
    )
    return {"status": "ok", "message_id": req.message_id}
