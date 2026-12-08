"""Is the right chunk in the top results?

Run:  python -m tests.retrieval_check      (after python -m ingest.index)
      python -m tests.retrieval_check --questions my.json --show 15

Compares three versions: embeddings only, plus keyword search, plus fetching a
named table/figure/equation/exercise. "rank" is the position of the first
expected chunk among all chunks.

A questions file is a JSON list of {"q": "...", "group": "...", "expect": [...]}.
Only "q" is required. Each item of "expect" gives the start of a chunk's "label",
"title", "kind" or "section"; leave "expect" empty for a question the book does
not answer. The default questions are only for tuning search, not the Stage 7 set.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

from app.retrieval import Retriever, embedding_function
from ingest.chunk import token_counter

QUESTIONS = Path(__file__).with_name("retrieval_questions.json")
VERSIONS = {"embeddings": {"use_keywords": False, "use_names": False},
            "+keywords": {"use_names": False},
            "+names": {}}  # the last one is what the app uses
DEPTHS = (1, 3, 8, 15)


def matches(chunk: dict, wanted: dict) -> bool:
    return all(chunk[key].startswith(value) for key, value in wanted.items())


def rank_of(found: list[dict], expect: list[dict]) -> int | None:
    return next((i for i, c in enumerate(found, 1) if any(matches(c, w) for w in expect)), None)


def name(chunk: dict) -> str:
    return (chunk["label"] or chunk["title"] or f"{chunk['kind']} in {chunk['section']}")[:44]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check what search returns for a set of questions.")
    ap.add_argument("--questions", type=Path, default=QUESTIONS)
    ap.add_argument("--show", type=int, default=0, help="list the top N chunks for every question")
    args = ap.parse_args(argv)

    questions = [{"group": "-", "expect": [], **q}
                 for q in json.loads(args.questions.read_text(encoding="utf-8"))]
    embed = embedding_function()
    retrievers = {v: Retriever(embed=embed, **options) for v, options in VERSIONS.items()}
    everything = len(retrievers["+names"].chunks)
    results = {v: [r.search(q["q"], k=everything) for q in questions] for v, r in retrievers.items()}
    app = results["+names"]
    answerable = [i for i, q in enumerate(questions) if q["expect"]]
    outsiders = [i for i, q in enumerate(questions) if not q["expect"]]
    ranks = {v: {i: rank_of(results[v][i], questions[i]["expect"]) or everything + 1 for i in answerable}
             for v in VERSIONS}

    print("rank of the first expected chunk (" + " / ".join(VERSIONS) + ")")
    for i, q in enumerate(questions):
        cells = " ".join(f"{ranks[v][i]:>4}" for v in VERSIONS) if i in ranks["+names"] else f"{'not given':>14}"
        print(f"  {q['group'][:11]:11} {cells}   {q['q'][:80]}")
        for n, c in enumerate(app[i][:args.show], 1):
            print(f"{'':8}{n:>2}. {c['id']} p{c['page']:<3} {name(c):44} similarity {c['similarity']:.3f}  "
                  f"vector #{c['vector_rank']}  keyword #{c['keyword_rank']}{'  named' if c['named'] else ''}")

    if answerable:
        print(f"\nhits per group ({' / '.join(VERSIONS)})")
        print(f"{'group':12} {'n':>3} " + "".join(f"| {'top ' + str(k):^14}" for k in DEPTHS))
        groups = dict.fromkeys(questions[i]["group"] for i in answerable)
        for group in [*groups, "ALL"]:
            ids = [i for i in answerable if group in ("ALL", questions[i]["group"])]
            cells = ["/".join(f"{sum(ranks[v][i] <= k for i in ids):>3} " for v in VERSIONS) for k in DEPTHS]
            print(f"{group[:12]:12} {len(ids):>3} " + "".join(f"| {c:14}" for c in cells))

        for k in (8, 15):
            missed = [i for i in answerable if ranks["+names"][i] > k]
            print(f"\nnot in the top {k} (app version): {len(missed)}")
            for i in missed:
                print(f"  rank {ranks['+names'][i]:>3}  {questions[i]['q']}")
                print(f"{'':12}first instead: {name(app[i][0])}")

    if outsiders:
        print("\nno expected chunk given (e.g. not in the book): best similarity, and the first chunk returned")
        for i in outsiders:
            best = max(c["similarity"] for c in app[i])
            print(f"  {best:.3f}  {questions[i]['q'][:60]:60}  {name(app[i][0])}")

    count = token_counter()
    print("\ntokens of chunk text sent for one question (embedding model's tokenizer)")
    for k in (8, 15):
        sizes = [sum(count(c["text"]) for c in found[:k]) for found in app]
        print(f"  top {k:>2}: median {statistics.median(sizes):.0f}, from {min(sizes)} to {max(sizes)}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
