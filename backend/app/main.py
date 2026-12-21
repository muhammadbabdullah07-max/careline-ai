"""CareLine AI backend entry point.

Run locally:  uvicorn app.main:app --reload
API docs:     http://localhost:8000/docs
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import auth, clinic_profile
from app.config import settings

app = FastAPI(title="CareLine AI API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(clinic_profile.router)


@app.get("/health", tags=["system"])
async def health():
    return {"status": "ok"}
