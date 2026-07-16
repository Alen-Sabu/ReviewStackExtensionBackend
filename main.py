from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers.auth import router as auth_router
from routers.review import router as review_router
from routers.settings import router as settings_router

app = FastAPI(title="ReviewStack Backend API", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(review_router)
app.include_router(settings_router)


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
