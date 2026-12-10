"""Stage 7: ask the test set, check each answer, and write a report.

Run:  python -m tests.run_test_set --name run1
      python -m tests.run_test_set --name run1 --only calc-4,figure-2   (ask these again)
      python -m tests.run_test_set --name run1 --wait                    (wait out Groq's daily limit)
      python -m tests.run_test_set --name run1 --recheck                 (check saved answers again)
      python -m tests.run_test_set --name run1 --report                  (rewrite the report only)

Each question goes through app.answer.answer(), the same function POST /ask calls,
and its reply is checked against the API's response model. Results are saved
after every question in notes/test-runs/<name>.json, and the report in <name>.md.
A second run with the same name asks only the questions not yet answered, so a
run stopped by Groq's daily limit can be finished later. One question costs
about 4,000 Groq tokens.

A question passes when:
  - the status is one of those allowed ("answered", "false_premise", "not_in_book");
  - a source is on one of the expected pages, and every expected label is a source;
  - the answer contains each expected piece of text (any one of its alternatives,
    ignoring case);
  - a calculation ends as expected (computed, missing_input or rejected);
  - a "not in the book" answer has no sources.
These checks are a first filter. The owner reads every answer against the PDF.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from app import llm
from app.answer import Result, answer
from app.calc import Outcome
from app.main import AskResponse
from app.retrieval import Retriever

HERE = Path(__file__).parent
QUESTIONS = HERE / "test_set.json"
RUNS = HERE.parent / "notes" / "test-runs"
GROUPS = ("text", "table", "figure", "calculation", "not in book", "false premise")


def load_questions(path: Path = QUESTIONS) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def alternatives(item) -> list[str]:
    return [item] if isinstance(item, str) else list(item)


# The LLM sometimes writes "Q‑learning" with a non-breaking hyphen (U+2011) or puts a
# narrow space in "η = 0.1". Compare text with those turned into plain "-" and " ".
SAME_AS = str.maketrans({"‐": "-", "‑": "-", " ": " ", " ": " ", " ": " "})


def plain(text: str) -> str:
    return text.translate(SAME_AS).lower()


def check(q: dict, result) -> list[str]:
    """What is wrong with one result; an empty list means it passed."""
    problems = []
    if result.status not in q["status"]:
        problems.append(f"status {result.status}, expected {' or '.join(q['status'])}")
    pages = {s["page"] for s in result.sources}
    labels = {s["label"] for s in result.sources}
    if q.get("pages") and not set(q["pages"]) & pages:
        problems.append(f"no source on page {' or '.join(map(str, q['pages']))}")
    problems += [f"{label} not in sources" for label in q.get("labels", []) if label not in labels]
    text = plain(result.answer)
    for item in q.get("contains", []):
        options = alternatives(item)
        if not any(plain(o) in text for o in options):
            problems.append("answer lacks " + " / ".join(repr(o) for o in options))
    calc = result.calc.status if result.calc else None
    if "calc" in q and calc != q["calc"]:
        problems.append(f"calculation {calc}, expected {q['calc']}")
    if "not_in_book" in q["status"] and len(q["status"]) == 1 and result.sources:
        problems.append("a refusal must have no sources")
    try:
        AskResponse.model_validate(result.response())
    except ValueError as exc:
        problems.append(f"reply breaks the API format: {exc}")
    return problems


def search_found(q: dict, retrieved: list[dict]) -> str:
    """Where the expected chunk ranked among those sent to the LLM. Tells a search
    miss apart from an answering mistake."""
    if not q.get("pages") and not q.get("labels"):
        return ""
    for rank, c in enumerate(retrieved, 1):
        if q.get("labels") and c["label"] in q["labels"]:
            return f"{c['label']} at rank {rank} of {len(retrieved)}"
    if q.get("labels"):
        return f"{', '.join(q['labels'])} not among the {len(retrieved)} chunks sent"
    ranks = [r for r, c in enumerate(retrieved, 1) if set(c["pages"]) & set(q["pages"])]
    return (f"a chunk on page {q['pages']} at rank {ranks[0]} of {len(retrieved)}" if ranks
            else f"no chunk on page {q['pages']} among the {len(retrieved)} sent")


# Groq's error messages name the account's organisation ("org_01..."); the saved
# results are committed, so that id is removed, as app/main.py keeps it from users.
ORG_ID_RE = re.compile(r"\borg_\w+")


def redact(message: str) -> str:
    return ORG_ID_RE.sub("org_[removed]", message)


def ask(q: dict, retriever) -> dict:
    """Ask one question and return its record for the JSON file."""
    started = time.perf_counter()
    record = {"id": q["id"], "asked": datetime.now().isoformat(timespec="seconds")}
    try:
        result = answer(q["q"], retriever)
    except llm.RateLimited:
        raise  # the caller stops the run: later questions would fail the same way
    except llm.LLMError as exc:
        return record | {"verdict": "ERROR", "problems": [f"LLM error: {redact(str(exc))}"],
                         "seconds": round(time.perf_counter() - started, 1)}
    retrieved = [retriever.chunks[i] for i in result.retrieved_ids if i in retriever.chunks]
    problems = check(q, result)
    return record | {
        "verdict": "FAIL" if problems else "PASS", "problems": problems,
        "status": result.status, "answer": result.answer, "sources": result.sources,
        "used_ids": result.used_ids, "note": result.note,
        "calc": f"{result.calc.status} {result.calc.detail}".strip() if result.calc else "",
        "search": search_found(q, retrieved),
        "retrieved": [f"{c['id']} p{c['page']} {c['label'] or c['type']}" for c in retrieved],
        "seconds": round(time.perf_counter() - started, 1)}


def recheck(q: dict, record: dict) -> dict:
    """Apply the checks again to a saved answer (after an expected answer is corrected).
    Uses no tokens. An LLM error stays an error."""
    if "answer" not in record:
        return record
    calc_status = record["calc"].split(" ", 1)[0] if record["calc"] else ""
    saved = Result(record["answer"], record["sources"], record["status"],
                   calc=Outcome(calc_status, "") if calc_status else None)
    problems = check(q, saved)
    return record | {"verdict": "FAIL" if problems else "PASS", "problems": problems}


# ---------------------------------------------------------------- the report

def _git_commit() -> str:
    try:
        sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True,
                             text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "app", "ingest"],
                               capture_output=True, text=True, check=True).stdout.strip()
        return sha + (" (with uncommitted changes to app/ or ingest/)" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def report(questions: list[dict], run: dict) -> str:
    results = run["results"]
    lines = [f"# Test run: {run['name']}", "",
             f"- Model: {run['model']}", f"- Code: commit {run['commit']}",
             f"- Questions: `tests/test_set.json`; runner: `tests/run_test_set.py`",
             "- PASS and FAIL are the runner's automatic checks. They are a first filter, "
             "not the final judgement: each answer is read against the PDF.", "",
             "## Summary", "", "| Group | Passed | Failed | Not run |", "|---|---|---|---|"]
    rows = [("all", questions)] + [(g, [q for q in questions if q["group"] == g]) for g in GROUPS]
    rows.append(("Mr. X's four", [q for q in questions if "mr-x" in q.get("tags", [])]))
    for name, qs in rows:
        verdicts = [results.get(q["id"], {}).get("verdict") for q in qs]
        lines.append(f"| {name} | {verdicts.count('PASS')} of {len(qs)} | "
                     f"{verdicts.count('FAIL') + verdicts.count('ERROR')} | {verdicts.count(None)} |")
    for group in GROUPS:
        lines += ["", f"## {group[0].upper() + group[1:]}", ""]
        for q in [q for q in questions if q["group"] == group]:
            r = results.get(q["id"])
            tags = f" ({', '.join(q['tags'])})" if q.get("tags") else ""
            lines += [f"### {q['id']} [{r['verdict'] if r else 'NOT RUN'}]{tags}", "",
                      f"**Question:** {q['q']}", "",
                      f"**Expected:** {q['expected']} *({q['where']})*", ""]
            if not r:
                continue
            if "answer" in r:
                sources = "; ".join(f"p{s['page']} {s['type']} {s['label']}".strip()
                                    for s in r["sources"]) or "none"
                lines += ["**Answer:**", "", *[f"> {x}" for x in r["answer"].splitlines()], "",
                          f"- Status: {r['status']}; sources: {sources}"]
                if r["calc"]:
                    lines.append(f"- Calculation: {r['calc']}")
                if r["search"]:
                    lines.append(f"- Search: {r['search']}")
                if r["note"]:
                    lines.append(f"- Code note: {_cell(r['note'])}")
            lines += [f"- Problem: {p}" for p in r["problems"]]
            lines += [f"- Asked {r['asked']}, {r['seconds']} s", ""]
    return "\n".join(lines).rstrip() + "\n"


# ---------------------------------------------------------------- running

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Ask the Stage 7 test set and write a report.")
    ap.add_argument("--name", required=True, help="run name, e.g. run1")
    ap.add_argument("--only", help="comma-separated ids to ask (again)")
    ap.add_argument("--report", action="store_true", help="only rewrite the report")
    ap.add_argument("--recheck", action="store_true",
                    help="check the saved answers again, without asking the LLM")
    ap.add_argument("--wait", action="store_true",
                    help="at Groq's daily limit, wait as long as it asks and go on, instead of stopping")
    ap.add_argument("--questions", type=Path, default=QUESTIONS)
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    questions = load_questions(args.questions)
    RUNS.mkdir(parents=True, exist_ok=True)
    data_path, report_path = RUNS / f"{args.name}.json", RUNS / f"{args.name}.md"
    if data_path.exists():
        run = json.loads(data_path.read_text(encoding="utf-8"))
    else:
        settings = llm.load_settings()
        run = {"name": args.name, "model": f"{settings.provider} {settings.model}",
               "commit": _git_commit(), "results": {}}

    def save():
        data_path.write_text(json.dumps(run, ensure_ascii=False, indent=1), encoding="utf-8")
        report_path.write_text(report(questions, run), encoding="utf-8")

    if args.recheck:
        for q in questions:
            if q["id"] in run["results"]:
                run["results"][q["id"]] = recheck(q, run["results"][q["id"]])
    elif not args.report:
        known = {q["id"] for q in questions}
        if args.only:
            wanted = [i.strip() for i in args.only.split(",")]
            unknown = [i for i in wanted if i not in known]
            if unknown:
                ap.error(f"unknown ids: {unknown}")
            todo = [q for q in questions if q["id"] in wanted]
        else:
            todo = [q for q in questions if run["results"].get(q["id"], {}).get("verdict")
                    not in ("PASS", "FAIL")]
        retriever = Retriever() if todo else None
        for n, q in enumerate(todo, 1):
            try:
                record = ask(q, retriever)
            except llm.RateLimited as exc:
                if not (args.wait and exc.retry_after):
                    wait = f" Groq asks to wait {exc.retry_after / 60:.0f} minutes." if exc.retry_after else ""
                    print(f"Stopped at {q['id']}: rate limit.{wait} Run the same command later "
                          "to ask the rest.", flush=True)
                    break
                # The daily limit refills continuously, so the asked wait is enough.
                print(f"{q['id']}: rate limit, waiting {exc.retry_after / 60:.0f} minutes "
                      f"(until {datetime.fromtimestamp(time.time() + exc.retry_after):%H:%M})",
                      flush=True)
                time.sleep(exc.retry_after + 5)
                try:
                    record = ask(q, retriever)
                except llm.RateLimited:
                    print(f"Stopped at {q['id']}: still rate limited after waiting.", flush=True)
                    break
            run["results"][q["id"]] = record
            save()
            print(f"[{n}/{len(todo)}] {q['id']} {record['verdict']} ({record['seconds']} s)  "
                  + "; ".join(record["problems"]), flush=True)
    save()
    verdicts = [run["results"].get(q["id"], {}).get("verdict") for q in questions]
    print(f"{verdicts.count('PASS')} of {len(questions)} passed, "
          f"{verdicts.count(None)} not run. Report: {report_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
