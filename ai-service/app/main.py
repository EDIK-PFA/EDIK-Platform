from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="EDIK AI Service")


class ChatRequest(BaseModel):
    question: str
    top_k: int = 5


@app.get("/health")
def health():
    return {"status": "UP"}


@app.post("/api/chat")
def chat(req: ChatRequest):
    # TODO (S5): embed question -> pgvector top-k (ACL-filtered) -> prompt -> LLM -> answer + sources
    return {"answer": None, "sources": [], "insufficient_evidence": True}
