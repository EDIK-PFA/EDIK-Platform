"""Recompute every vector after a change of EMBEDDING_MODEL: python -m app.reindex

Uses the text already stored, so the PDFs are not read again. Everything happens in
one transaction: if anything fails, the previous vectors stay in place.
"""
from .pipeline import connect, embed


def reindex():
    size = next(embed(["dimension"])).count(",") + 1
    with connect() as db:
        # Searches continue during the computation, indexing waits.
        db.execute("LOCK TABLE chunks IN SHARE ROW EXCLUSIVE MODE")
        rows = db.execute("SELECT id, content FROM chunks ORDER BY id").fetchall()
        db.execute(f"ALTER TABLE chunks ADD COLUMN new_embedding vector({size})")
        vectors = embed([content for _, content in rows])
        with db.cursor() as cursor:
            cursor.executemany("UPDATE chunks SET new_embedding=%s::vector WHERE id=%s",
                               ((vector, id) for (id, _), vector in zip(rows, vectors, strict=True)))
        db.execute("ALTER TABLE chunks DROP COLUMN embedding")
        db.execute("ALTER TABLE chunks RENAME COLUMN new_embedding TO embedding")
        db.execute("ALTER TABLE chunks ALTER COLUMN embedding SET NOT NULL")
        db.execute("CREATE INDEX chunks_embedding_idx ON chunks USING hnsw (embedding vector_cosine_ops)")
    return len(rows), size


if __name__ == "__main__":
    print("%d passages re-indexed, %d dimensions" % reindex())
