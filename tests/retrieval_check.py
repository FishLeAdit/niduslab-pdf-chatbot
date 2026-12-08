"""Is the right chunk in the top results?  With and without the query prefix.

Run:  python -m tests.retrieval_check      (after python -m ingest.index)

The questions are in retrieval_questions.json. They are reworded rather than
copied from the book, and are only for tuning search; they are not the Stage 7
test set. "rank" is the position of the first expected chunk in the top 8.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from app.retrieval import QUERY_PREFIX, TOP_K, Retriever, embedding_function

QUESTIONS = Path(__file__).with_name("retrieval_questions.json")


def matches(chunk: dict, wanted: dict) -> bool:
    return all(chunk[key].startswith(value) for key, value in wanted.items())


def rank_of(found: list[dict], expect: list[dict]) -> int | None:
    return next((i for i, c in enumerate(found, 1) if any(matches(c, w) for w in expect)), None)


def name(chunk: dict) -> str:
    return (chunk["label"] or chunk["title"] or f"{chunk['kind']} in {chunk['section']}")[:44]


def main() -> int:
    questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    embed = embedding_function()
    variants = {"plain": Retriever(embed=embed, prefix=""),
                "prefix": Retriever(embed=embed, prefix=QUERY_PREFIX)}
    results = {v: [r.search(q["q"]) for q in questions] for v, r in variants.items()}

    print(f"{'group':12} {'rank':>10} {'top score':>13}   question / top result with prefix")
    print(f"{'':12} {'plain pref':>10} {'plain  pref':>13}")
    for i, q in enumerate(questions):
        found = {v: results[v][i] for v in variants}
        ranks = {v: (rank_of(found[v], q["expect"]) or "-") if q["expect"] else "n/a" for v in variants}
        print(f"{q['group']:12} {ranks['plain']!s:>5}{ranks['prefix']!s:>5} "
              f"{found['plain'][0]['score']:7.3f}{found['prefix'][0]['score']:6.3f}   {q['q'][:70]}")
        if q["expect"] and ranks["prefix"] != 1:
            print(f"{'':40}   top was: {name(found['prefix'][0])}")
        elif not q["expect"]:
            print(f"{'':40}   closest: {name(found['prefix'][0])}")

    answerable = [i for i, q in enumerate(questions) if q["expect"]]
    groups = dict.fromkeys(questions[i]["group"] for i in answerable)
    print(f"\n{'group':12} {'n':>3} | {'top 1':>11} | {'top 3':>11} | {'top ' + str(TOP_K):>11}   (plain / prefix)")
    for group in [*groups, "ALL"]:
        ids = [i for i in answerable if group in ("ALL", questions[i]["group"])]
        cells = []
        for k in (1, 3, TOP_K):
            hits = [sum((rank_of(results[v][i][:k], questions[i]["expect"]) is not None) for i in ids)
                    for v in variants]
            cells.append(f"{hits[0]:>4} / {hits[1]:<4}")
        print(f"{group:12} {len(ids):>3} | " + " | ".join(cells))

    print("\nTop-result similarity: answerable vs not in the book")
    for v in variants:
        inside = sorted(results[v][i][0]["score"] for i in answerable)
        outside = sorted(results[v][i][0]["score"] for i in range(len(questions)) if i not in answerable)
        overlap = sum(s <= outside[-1] for s in inside)
        print(f"  {v:7} answerable {inside[0]:.3f} to {inside[-1]:.3f} | not in book {outside[0]:.3f} to "
              f"{outside[-1]:.3f} | {overlap} of {len(inside)} answerable score no higher than the best outsider")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
