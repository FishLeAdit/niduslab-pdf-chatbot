"""Live check of the running API: send questions one after another, record what happens.

Start the server first:   uvicorn app.main:app
Then:                     python -m tests.api_check --out notes/api-check-stage6.txt

By default it sends the 8 Stage 4 questions and the first and fifth calculation
questions (house price, medical test): 10 real LLM calls, about 41,000 Groq tokens.
Each line records the HTTP status, the time taken, the answer and the sources.
A question passes if the status is 200, a "not_in_book" question has no sources,
and any expected page and text are present. Rate-limit (429) replies are recorded
as such, since seeing how the API handles them is part of the check.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import httpx

HERE = Path(__file__).parent
URL = "http://127.0.0.1:8000/ask"


def default_questions() -> list[dict]:
    answers = json.loads((HERE / "answer_questions.json").read_text(encoding="utf-8"))
    calcs = json.loads((HERE / "calc_questions.json").read_text(encoding="utf-8"))
    return answers + [calcs[0], calcs[4]]


def problems_with(item: dict, code: int, body: dict) -> list[str]:
    if code != 200:
        return [f"HTTP {code}"]
    found = []
    pages = {s["page"] for s in body["sources"]}
    if item["status"] == ["not_in_book"] and body["sources"]:
        found.append("expected a refusal with no sources")
    if item.get("pages") and not set(item["pages"]) & pages:
        found.append(f"no source on page {item['pages']}")
    found += [f"answer lacks {s!r}" for s in item.get("contains", []) if s not in body["answer"]]
    return found


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Send questions to the running API one after another.")
    ap.add_argument("--url", default=URL)
    ap.add_argument("--out", type=Path, help="also write the report to this file")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    lines, passed, items = [], 0, default_questions()
    started = time.perf_counter()
    with httpx.Client(timeout=600) as client:
        for n, item in enumerate(items, 1):
            t0 = time.perf_counter()
            resp = client.post(args.url, json={"question": item["q"]})
            seconds = time.perf_counter() - t0
            body = resp.json()
            problems = problems_with(item, resp.status_code, body)
            passed += not problems
            block = [f"{n}. [{'PASS' if not problems else 'FAIL'}] HTTP {resp.status_code} "
                     f"in {seconds:.1f}s  {item['q']}"]
            if "retry-after" in resp.headers:
                block.append(f"   Retry-After: {resp.headers['retry-after']}")
            block.append("   body: " + json.dumps(body, ensure_ascii=False))
            block += [f"   problem: {p}" for p in problems]
            print("\n".join(block), flush=True)
            lines += block + [""]
    total = time.perf_counter() - started
    summary = f"{passed} of {len(items)} passed, {total:.0f}s in all"
    print(summary)
    if args.out:
        args.out.write_text("\n".join(lines + [summary]) + "\n", encoding="utf-8")
    return 0 if passed == len(items) else 1


if __name__ == "__main__":
    sys.exit(main())
