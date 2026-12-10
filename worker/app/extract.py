"""Page-by-page text extraction with PyMuPDF (US4).

The page number is kept with each piece of text so that answers can cite
"document X, page N" later on (US8).
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import pymupdf

# Below this many characters for the whole document we consider there is no
# usable text layer (typically a scanned PDF). OCR is out of scope for the MVP.
MIN_DOCUMENT_CHARS = 20


class ExtractionError(Exception):
    """The PDF cannot be indexed. The message is shown to the user (FAILED)."""


@dataclass(frozen=True)
class Page:
    number: int  # 1-based, as displayed in PDF readers
    text: str


def clean_text(raw: str) -> str:
    """Normalize Unicode and collapse blank space, keeping paragraphs.

    NFKC turns Arabic presentation forms (U+FB50-U+FEFF) back into standard
    letters and splits typographic ligatures (e.g. "ﬁ" -> "fi"), so that the
    text can be searched like what users type.
    """
    text = unicodedata.normalize("NFKC", raw)
    text = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t\f\v ]+", " ", text)          # runs of spaces -> one space
    text = re.sub(r" *\n *", "\n", text)                   # trim spaces around newlines
    text = re.sub(r"\n{3,}", "\n\n", text)                 # at most one blank line
    return text.strip()


def extract_pages(path: str | Path) -> list[Page]:
    """Return the text of every non-empty page, with its page number.

    Raises ExtractionError when the file is missing, is not a PDF, is
    password-protected, or has no extractable text (scanned document).
    """
    path = Path(path)
    if not path.is_file():
        raise ExtractionError(f"Fichier introuvable : {path.name}")

    try:
        doc = pymupdf.open(path, filetype="pdf")
    except Exception as exc:  # PyMuPDF raises several types for corrupt files
        raise ExtractionError("Le fichier n'est pas un PDF valide ou il est corrompu.") from exc

    with doc:
        if doc.needs_pass:
            raise ExtractionError("Le PDF est protégé par un mot de passe.")
        if doc.page_count == 0:
            raise ExtractionError("Le PDF ne contient aucune page.")

        pages: list[Page] = []
        for index, page in enumerate(doc):
            try:
                text = clean_text(page.get_text("text", sort=True))
            except Exception as exc:
                raise ExtractionError(f"Lecture impossible de la page {index + 1}.") from exc
            if text:
                pages.append(Page(number=index + 1, text=text))

    if sum(len(p.text) for p in pages) < MIN_DOCUMENT_CHARS:
        raise ExtractionError(
            "Aucun texte exploitable : le PDF est probablement scanné (OCR non pris en charge)."
        )
    return pages
