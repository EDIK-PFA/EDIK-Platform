"""Event payloads exchanged through RabbitMQ (see docs/contracts/events.md).

Rule 2 of the cahier des charges: events carry identifiers only, never the PDF.
"""
from __future__ import annotations

import json
import uuid

UPLOADED_QUEUE = "document.uploaded"
FAILED_QUEUE = "document.failed"


class InvalidMessage(Exception):
    pass


def parse_document_id(body: bytes) -> str:
    """Read the documentId from a document.uploaded message.

    Accepts the JSON contract {"documentId": "<uuid>"} and, for manual tests,
    a bare UUID string.
    """
    text = body.decode("utf-8", errors="replace").strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        data = text
    raw = data.get("documentId") if isinstance(data, dict) else data
    try:
        return str(uuid.UUID(str(raw)))
    except (ValueError, TypeError) as exc:
        raise InvalidMessage(f"documentId manquant ou invalide : {text[:100]!r}") from exc


def failed_event(document_id: str, error: str) -> bytes:
    return json.dumps({"documentId": document_id, "error": error}, ensure_ascii=False).encode()
