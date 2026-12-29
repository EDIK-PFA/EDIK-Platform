"""Evaluation documents: fictional texts turned into PDFs, plus any PDF placed in corpus/."""
import json
import shutil
from pathlib import Path

import pymupdf

HERE = Path(__file__).parent
SEPARATOR = "\n=====\n"


def pages(path):
    return path.read_text(encoding="utf-8").split(SEPARATOR)


def build(folder):
    """Create one PDF per text, copy existing PDFs, and return their paths."""
    folder = Path(folder)
    for source in sorted((HERE / "corpus").glob("*.txt")):
        with pymupdf.open() as pdf:
            for text in pages(source):
                area = pymupdf.Rect(50, 50, 545, 790)
                if pdf.new_page().insert_textbox(area, text, fontsize=11) < 0:
                    raise ValueError(f"Page too long in {source.name}")
            pdf.save(folder / (source.stem + ".pdf"))
    for source in (HERE / "corpus").glob("*.pdf"):
        shutil.copy(source, folder)
    return sorted(folder.glob("*.pdf"))


def questions():
    return json.loads((HERE / "questions.json").read_text(encoding="utf-8"))
