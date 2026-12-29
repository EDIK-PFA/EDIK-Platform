"""Text vectors from an OpenAI-compatible endpoint (Ollama by default)."""
import os

import httpx

BATCH = 32


class EmbeddingUnavailable(Exception):
    """The embedding service cannot answer for now: worth trying again later."""


def embed(texts):
    """Yield one vector per text, in the format expected by pgvector."""
    url = os.getenv("EMBEDDING_BASE_URL", "http://localhost:11434/v1").rstrip("/") + "/embeddings"
    headers = {"Authorization": "Bearer " + (os.getenv("EMBEDDING_API_KEY") or "none")}
    name = os.getenv("EMBEDDING_MODEL", "bge-m3")
    for start in range(0, len(texts), BATCH):
        batch = texts[start:start + BATCH]
        try:
            response = httpx.post(url, headers=headers, json={"model": name, "input": batch},
                                  timeout=httpx.Timeout(120, connect=5))
        except httpx.TransportError as error:
            raise EmbeddingUnavailable(f"No answer from {url}") from error
        # Wrong key, model not installed, quota reached or server starting: not the document's fault.
        if response.status_code in (401, 403, 404, 429, 503):
            raise EmbeddingUnavailable(f"HTTP {response.status_code} from {url} for model {name}")
        response.raise_for_status()
        data = sorted(response.json()["data"], key=lambda item: item["index"])
        if len(data) != len(batch):
            raise ValueError("Unexpected number of vectors")
        for item in data:
            yield str(item["embedding"])
