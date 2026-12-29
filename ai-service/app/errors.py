"""Clear HTTP errors when the search cannot run."""
import logging

import psycopg
from fastapi.responses import JSONResponse

from .embeddings import EmbeddingUnavailable


def search_unavailable(request, error):
    if isinstance(error, EmbeddingUnavailable):
        logging.error("Search unavailable: %s", error)
    else:
        logging.error("Vectors may not match EMBEDDING_MODEL, run: python -m app.reindex (%s)", error)
    return JSONResponse({"detail": "Search unavailable"}, 503)


HANDLERS = {EmbeddingUnavailable: search_unavailable, psycopg.errors.DataException: search_unavailable}
