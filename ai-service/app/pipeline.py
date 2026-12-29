import os
from functools import lru_cache
from pathlib import Path

import psycopg
import pymupdf


# Passages scoring lower are not considered evidence. Checked in evaluation/README.md.
MIN_SCORE = float(os.getenv("MIN_SCORE", "0.35"))


def connect():
    return psycopg.connect(host=os.getenv("DB_HOST", "localhost"),
                           dbname=os.environ["POSTGRES_DB"],
                           user=os.environ["POSTGRES_USER"],
                           password=os.environ["POSTGRES_PASSWORD"])


@lru_cache(maxsize=1)
def model():
    from fastembed import TextEmbedding
    return TextEmbedding(os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"))


def embed(texts):
    for vector in model().embed(texts):
        if len(vector) != 384:
            raise ValueError("Expected vector(384)")
        yield str(vector.tolist())


def extract(path):
    with pymupdf.open(path) as pdf:
        for number, page in enumerate(pdf, 1):
            words = page.get_text(sort=True).replace("\x00", " ").split()
            for start in range(0, len(words), 120):
                yield number, " ".join(words[start:start + 150])
                if start + 150 >= len(words):
                    break


def ingest(document_id):
    with connect() as db:
        row = db.execute("""UPDATE documents SET status='PROCESSING', error=NULL
                            WHERE id=%s AND status <> 'READY' RETURNING file_path""",
                         (document_id,)).fetchone()
    if not row:
        return
    path = Path(os.getenv("STORAGE_DIR", "./storage/pdfs")) / row[0]
    chunks = list(extract(path))
    if not chunks:
        raise ValueError("No text")
    vectors = embed([text for _, text in chunks])
    # Replace the entire index and mark READY in one transaction.
    with connect() as db:
        db.execute("DELETE FROM chunks WHERE document_id=%s", (document_id,))
        for i, ((page, text), vector) in enumerate(zip(chunks, vectors, strict=True)):
            db.execute("""INSERT INTO chunks(document_id, chunk_index, page_number, content, embedding)
                          VALUES (%s,%s,%s,%s,%s::vector)""", (document_id, i, page, text, vector))
        db.execute("UPDATE documents SET status='READY' WHERE id=%s", (document_id,))


def search(owner, question, limit):
    vector = next(embed([question]))
    with connect() as db:
        rows = db.execute("""
            WITH owned AS MATERIALIZED (
              SELECT d.id, d.title, c.page_number, c.content, c.embedding
              FROM documents d JOIN chunks c ON d.id=c.document_id
              WHERE d.owner_id=%s AND d.status='READY'
            )
            SELECT id,title,page_number,content,1-(embedding <=> %s::vector) AS score
            FROM owned ORDER BY score DESC LIMIT %s
        """, (owner, vector, limit)).fetchall()
    return [dict(documentId=id, title=title, page=page, content=text, score=score)
            for id, title, page, text, score in rows if score >= MIN_SCORE]
