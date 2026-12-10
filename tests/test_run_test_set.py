"""The Stage 7 runner's checks and the test set's shape. No LLM, no index."""

from collections import Counter

from app.answer import Result
from app.calc import Outcome
from tests.run_test_set import (GROUPS, check, load_questions, recheck, redact, report,
                                search_found)

SOURCE = {"section": "3.5 Regularisation", "page": 18, "type": "table", "label": "Table 3.5.1"}


def result(answer="Only lasso does.", sources=(SOURCE,), status="answered", calc=None):
    return Result(answer, list(sources), status, calc=calc)


def test_question_set_meets_the_brief():
    qs = load_questions()
    assert len(qs) >= 20
    assert len({q["id"] for q in qs}) == len(qs)
    counts = Counter(q["group"] for q in qs)
    for group in ("text", "table", "figure", "calculation", "not in book"):
        assert counts[group] >= 4, group
    assert counts["false premise"] >= 1
    assert sum("reworded" in q.get("tags", []) for q in qs) >= 2
    mr_x = [q["q"] for q in qs if "mr-x" in q.get("tags", [])]
    assert len(mr_x) == 4
    for q in qs:
        assert q["group"] in GROUPS and q["expected"] and q["where"] and q["status"]


def test_a_good_answer_passes():
    q = {"status": ["answered", "false_premise"], "pages": [18], "labels": ["Table 3.5.1"],
         "contains": [["lasso"]]}
    assert check(q, result()) == []


def test_each_kind_of_problem_is_reported():
    q = {"status": ["false_premise"], "pages": [35], "labels": ["Table 7.2.1"],
         "contains": [["one after another", "sequential"]], "calc": "computed"}
    problems = check(q, result())
    assert problems == ["status answered, expected false_premise", "no source on page 35",
                        "Table 7.2.1 not in sources",
                        "answer lacks 'one after another' / 'sequential'",
                        "calculation None, expected computed"]


def test_text_match_ignores_case_and_accepts_any_alternative():
    q = {"status": ["answered"], "contains": [["reject"], ["k-NN", "nearest neighbour"]]}
    assert check(q, result("Reject. The k-nearest neighbour method...")) == []


def test_non_breaking_hyphens_and_spaces_match_plain_ones():
    # Seen in run 1: the LLM wrote "Q‑learning" with U+2011 and the check failed it.
    q = {"status": ["answered"], "contains": [["Q-learning"], ["η = 0.1"]]}
    assert check(q, result("It lists Q‑learning; η = 0.1.")) == []


def test_recheck_uses_the_saved_answer():
    record = {"id": "x", "verdict": "FAIL", "problems": ["old"], "status": "answered",
              "answer": "Q‑learning", "sources": [SOURCE], "calc": "computed ", "asked": "",
              "seconds": 1}
    q = {"status": ["answered"], "contains": [["Q-learning"]], "calc": "computed"}
    assert recheck(q, record)["verdict"] == "PASS"
    assert recheck(dict(q, calc="missing_input"), record)["problems"] == [
        "calculation computed, expected missing_input"]
    error = {"id": "x", "verdict": "ERROR", "problems": ["LLM error"]}
    assert recheck(q, error) == error


def test_groq_organisation_id_is_removed_from_saved_errors():
    message = "HTTP 413: Request too large in organization `org_01abcXYZ` service tier"
    assert redact(message) == "HTTP 413: Request too large in organization `org_[removed]` service tier"


def test_a_refusal_with_sources_fails():
    q = {"status": ["not_in_book"]}
    assert check(q, result(status="not_in_book")) == ["a refusal must have no sources"]
    assert check(q, result(status="not_in_book", sources=[])) == []


def test_calculation_outcome_is_checked():
    q = {"status": ["answered"], "calc": "missing_input"}
    assert check(q, result(calc=Outcome("missing_input", "I also need..."))) == []
    assert check(q, result(calc=Outcome("computed", "...", 0.5))) == [
        "calculation computed, expected missing_input"]


def test_reply_outside_the_api_format_fails():
    bad = dict(SOURCE, page=99)
    q = {"status": ["answered"]}
    assert any("API format" in p for p in check(q, result(sources=[bad])))


def test_search_rank_of_the_expected_chunk():
    chunks = [{"label": "", "pages": [17]}, {"label": "Table 3.5.1", "pages": [18]}]
    assert search_found({"labels": ["Table 3.5.1"], "pages": [18]}, chunks) == \
        "Table 3.5.1 at rank 2 of 2"
    assert search_found({"pages": [17]}, chunks) == "a chunk on page [17] at rank 1 of 2"
    assert search_found({"pages": [40]}, chunks) == "no chunk on page [40] among the 2 sent"
    assert search_found({}, chunks) == ""


def test_report_counts_groups_and_unrun_questions():
    qs = load_questions()
    run = {"name": "t", "model": "fake", "commit": "abc",
           "results": {qs[0]["id"]: {"id": qs[0]["id"], "verdict": "PASS", "problems": [],
                                     "asked": "now", "seconds": 1.0}}}
    text = report(qs, run)
    assert f"| all | 1 of {len(qs)} | 0 | {len(qs) - 1} |" in text
    assert "| Mr. X's four | 0 of 4 |" in text
    assert "[NOT RUN]" in text
