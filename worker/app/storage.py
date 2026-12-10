"""Locate a stored PDF on the volume shared with document-service."""
from __future__ import annotations

from pathlib import Path

from .extract import ExtractionError


def resolve_pdf_path(file_path: str, storage_dir: str | Path) -> Path:
    """Return the absolute path of a stored PDF, refusing anything outside storage_dir.

    document-service may store either an absolute path or a path relative to
    the storage directory; both are accepted.
    """
    root = Path(storage_dir).resolve()
    candidate = Path(file_path)
    resolved = (candidate if candidate.is_absolute() else root / candidate).resolve()
    if not resolved.is_relative_to(root):
        raise ExtractionError("Chemin de fichier refusé (hors du répertoire de stockage).")
    return resolved
