from contextlib import asynccontextmanager
from threading import Event, Thread

from fastapi import FastAPI, Header
from pydantic import BaseModel, Field, ConfigDict

from .llm import generate
from .pipeline import search
from .ingestion import listen


@asynccontextmanager
async def lifespan(app):
    stop = Event()
    listener = Thread(target=listen, args=(stop,), name="ingestion", daemon=True)
    listener.start()
    try:
        yield
    finally:
        stop.set()
        listener.join(timeout=10)


app = FastAPI(title="EDIK AI Service", lifespan=lifespan)


class ChatRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=10)


@app.get("/health")
def health():
    return {"status": "UP"}


@app.post("/api/chat")
def chat(req: ChatRequest, x_user_id: str = Header()):
    sources = search(x_user_id, req.question, req.top_k)
    answer, mode, model = generate(req.question, sources) if sources else (None, "excerpts", None)
    return {"answer": answer, "mode": mode, "model": model, "sources": sources,
            "insufficient_evidence": not sources}
