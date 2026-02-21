
from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.core.config import settings
from app.db.database import create_tables
from app.services.vector_service import VectorService
from app.api import ingestion, chat
from app.models.response_models import HealthResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("    Starting RAG backend...")
    print(f"   LLM model   : {settings.OLLAMA_CHAT_MODEL}")
    print(f"   Embed model : {settings.OLLAMA_EMBED_MODEL}")
    print(f"   Ollama URL  : {settings.OLLAMA_BASE_URL}")

    await create_tables()
    print(" SQLite tables ready")

    await VectorService.setup()
    print(" Qdrant collection ready")

    print(" Ready! Visit http://localhost:8000/docs")
    yield
    print(" Shutting down...")


app = FastAPI(
    title       = "RAG Backend",
    description = (
        "Fully local RAG backend.\n\n"
        "**API 1 — Document Ingestion** (`/documents`): Upload PDFs/TXTs\n\n"
        "**API 2 — Conversational RAG** (`/chat`): Chat + interview booking"
    ),
    version  = "1.0.0",
    lifespan = lifespan,
)

app.include_router(ingestion.router)
app.include_router(chat.router)


@app.get("/", response_model=HealthResponse, tags=["Health"])
async def root():
    return HealthResponse(
        status  = "ok",
        message = "Local RAG backend running.",
        models  = {
            "chat_model":       settings.OLLAMA_CHAT_MODEL,
            "embedding_model":  settings.OLLAMA_EMBED_MODEL,
            "ollama_url":       settings.OLLAMA_BASE_URL,
            "embedding_dim":    settings.EMBEDDING_DIM,
        },
    )