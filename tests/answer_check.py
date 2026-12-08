"""Live check of answering: refusals, false premises and a few that must be answered.

Run:  python -m tests.answer_check                 (calls the real LLM, once per question)
      python -m tests.answer_check --out notes/answer-check.txt

      python -m tests.answer_check --questions tests/calc_questions.json

A questions file is a JSON list of {"q": "...", "status": [...], "pages": [...]}.
"status" lists the acceptable statuses. "pages", if given, must share at least one
page with the returned sources. Optional: "contains", strings the answer must
include, and "calc", the expected calculation outcome (computed, missing_input,
rejected). These are the Stage 4 and 5 checks, not the Stage 7 test set.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from app.answer import answer
from app.llm import LLMError
from app.retrieval import Retriever

QUESTIONS = Path(__file__).with_name("answer_questions.json")


def check(item: dict, result) -> list[str]:
    problems = []
    if result.status not in item["status"]:
        problems.append(f"status {result.status}, expected {' or '.join(item['status'])}")
    wanted = set(item.get("pages", []))
    if wanted and not wanted & {s["page"] for s in result.sources}:
        problems.append(f"no source on page {sorted(wanted)}")
    problems += [f"answer lacks {s!r}" for s in item.get("contains", []) if s not in result.answer]
    calc = result.calc.status if result.calc else None
    if "calc" in item and calc != item["calc"]:
        problems.append(f"calculation {calc}, expected {item['calc']}")
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Ask the real LLM a few questions and check the outcome.")
    ap.add_argument("--questions", type=Path, default=QUESTIONS)
    ap.add_argument("--out", type=Path, help="also write the report to this file")
    args = ap.parse_args(argv)

    items = json.loads(args.questions.read_text(encoding="utf-8"))
    retriever = Retriever()
    lines, passed = [], 0
    for n, item in enumerate(items, 1):
        try:
            result = answer(item["q"], retriever)
            problems = check(item, result)
            detail = [f"status: {result.status}   used: {', '.join(result.used_ids) or '-'}",
                      f"answer: {result.answer}",
                      "sources: " + json.dumps(result.sources, ensure_ascii=False)]
            if result.note:
                detail.append(f"note: {result.note}")
            if result.calc:
                detail.append(f"calculation: {result.calc.status} {result.calc.detail}".rstrip())
        except LLMError as exc:
            problems, detail = [f"LLM error: {exc}"], []
        passed += not problems
        lines += [f"{n}. [{'PASS' if not problems else 'FAIL'}] {item['q']}  ({item.get('from', '')})"]
        lines += [f"   {d}" for d in detail + [f"problem: {p}" for p in problems]] + [""]
        print("\n".join(lines[-(len(detail) + len(problems) + 2):]), flush=True)

    summary = f"{passed} of {len(items)} passed"
    print(summary)
    if args.out:
        args.out.write_text("\n".join(lines + [summary]) + "\n", encoding="utf-8")
    return 0 if passed == len(items) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
