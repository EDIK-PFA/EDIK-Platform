"""Measure the search quality with the real pipeline: python -m evaluation.run

Documents are indexed under a temporary owner, then deleted.
"""
import argparse
import json
import os
import statistics
import time
from collections import defaultdict
from tempfile import TemporaryDirectory
from uuid import uuid4

from app import pipeline

from .corpus import build, questions

DEPTH = 10
THRESHOLDS = [0, .1, .15, .2, .25, .3, .35, .4, .45, .5, .55, .6]


def rank(question, results):
    """Position of the expected page, starting at 1, or None."""
    expected = (question["document"] + ".pdf", question["page"])
    found = [(r["title"], r["page"]) for r in results]
    return found.index(expected) + 1 if expected in found else None


def scores(rows):
    ranks = [r["rank"] for r in rows]
    return {"questions": len(ranks),
            **{f"recall@{k}": sum(bool(x) and x <= k for x in ranks) / len(ranks) for k in (1, 3, 5)},
            "mrr": sum(1 / x for x in ranks if x) / len(ranks)}


def threshold(rows, value):
    """Effect of a minimum score: pages still found in the top 5, and unanswerable questions rejected."""
    known = [r for r in rows if r["document"]]
    unknown = [r for r in rows if not r["document"]]
    kept = sum(bool(r["rank"]) and r["rank"] <= 5 and r["results"][r["rank"] - 1]["score"] >= value for r in known)
    refused = sum(not any(x["score"] >= value for x in r["results"][:5]) for r in unknown)
    return kept, len(known), refused, len(unknown)


def measure():
    owner = f"evaluation-{uuid4()}"
    previous = pipeline.MIN_SCORE, os.environ.get("STORAGE_DIR")
    pipeline.MIN_SCORE = -1  # keep every score, thresholds are applied afterwards
    try:
        with TemporaryDirectory() as folder:
            os.environ["STORAGE_DIR"] = folder
            for path in build(folder):
                with pipeline.connect() as db:
                    document = db.execute("""INSERT INTO documents(title, file_path, size, owner_id)
                                             VALUES (%s,%s,%s,%s) RETURNING id""",
                                          (path.name, path.name, path.stat().st_size, owner)).fetchone()[0]
                pipeline.ingest(document)
        rows = []
        for question in questions():
            start = time.perf_counter()
            results = pipeline.search(owner, question["question"], DEPTH)
            elapsed = (time.perf_counter() - start) * 1000
            rows.append({**question, "ms": elapsed, "rank": rank(question, results) if question["document"] else None,
                         "results": [{k: r[k] for k in ("title", "page", "score")} for r in results]})
        return rows
    finally:
        with pipeline.connect() as db:
            db.execute("DELETE FROM documents WHERE owner_id=%s", (owner,))
        pipeline.MIN_SCORE = previous[0]
        if previous[1] is None:
            os.environ.pop("STORAGE_DIR", None)
        else:
            os.environ["STORAGE_DIR"] = previous[1]


def report(rows):
    groups = defaultdict(list)
    for row in rows:
        if row["document"]:
            groups["toutes"].append(row)
            groups[row["type"]].append(row)
    print("| Questions | Nombre | Recall@1 | Recall@3 | Recall@5 | MRR |\n|---|---|---|---|---|---|")
    for name, group in groups.items():
        s = scores(group)
        print(f"| {name} | {s['questions']} | {s['recall@1']:.0%} | {s['recall@3']:.0%} | {s['recall@5']:.0%} | {s['mrr']:.2f} |")
    print("\n| Seuil | Bonne page gardée (top 5) | Questions sans réponse écartées |\n|---|---|---|")
    for value in THRESHOLDS:
        kept, known, refused, unknown = threshold(rows, value)
        print(f"| {value:.2f} | {kept}/{known} | {refused}/{unknown} |")
    times = sorted(r["ms"] for r in rows)
    print(f"\nTemps de recherche : médiane {statistics.median(times):.0f} ms, maximum {times[-1]:.0f} ms")
    print("\nBonne page absente de la première place :")
    for r in rows:
        if r["document"] and r["rank"] != 1:
            top = r["results"][0]
            print(f"- n°{r['id']} (rang {r['rank'] or f'> {DEPTH}'}) {r['question']} "
                  f"Attendu {r['document']} p. {r['page']}, obtenu {top['title']} p. {top['page']}")
    print("\nMeilleur score des questions sans réponse :")
    for r in rows:
        if not r["document"]:
            print(f"- {max((x['score'] for x in r['results']), default=0):.2f} {r['question']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", help="also save the detailed results in this file")
    args = parser.parse_args()
    results = measure()
    report(results)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as file:
            json.dump(results, file, ensure_ascii=False, indent=1)
