"""Stage 6 checks for POST /ask, with a fake search and a fake LLM. No real LLM calls.

What is tested: the exact response format, input checks, and that each failure
(LLM error, rate limit, unreadable index) becomes a clear HTTP error.
"""

import json

import pytest
from fastapi.testclient import TestClient

from app import answer as A
from app import llm
from app.main import (LLM_FAILED_MESSAGE, MAX_QUESTION_CHARS, NOT_READY_MESSAGE,
                      TOO_LARGE_MESSAGE, create_app)
from app.retrieval import IndexNotReady, Retriever
from tests.test_answer import FakeRetriever, chunk, fake_llm


def client_for(retriever=None, generate=None, **kw) -> TestClient:
    app = create_app(retriever if retriever is not None else FakeRetriever(),
                     generate or fake_llm(), **kw)
    return TestClient(app)


def ask(client, body):
    with client:  # runs the app's startup, as the real server does
        return client.post("/ask", json=body)


def raising(exc):
    def generate(prompt, json_schema=None):
        raise exc
    return generate


# ---------------------------------------------------------------- the contract

def test_an_answer_has_exactly_the_contract_format():
    resp = ask(client_for(generate=fake_llm(ids=["c002", "c004"])), {"question": "What is ridge?"})
    assert resp.status_code == 200
    assert resp.json() == {"answer": "An answer.", "sources": [
        {"section": "3.5 Regularisation", "page": 18, "type": "table", "label": "Table 3.5.1"},
        {"section": "4.1 Logistic Regression", "page": 20, "type": "formula", "label": ""}]}


def test_not_in_the_book_returns_the_message_and_empty_sources():
    resp = ask(client_for(generate=fake_llm("not_in_book", ids=[])), {"question": "What is SMOTE?"})
    assert resp.status_code == 200
    assert resp.json() == {"answer": A.NOT_IN_BOOK_MESSAGE, "sources": []}


def test_the_question_reaches_search_without_surrounding_spaces():
    retriever = FakeRetriever()
    ask(client_for(retriever), {"question": "  What is a baseline?\n"})
    assert retriever.asked[0][0] == "What is a baseline?"


def test_a_page_outside_the_book_is_a_server_error_not_a_wrong_answer():
    # The response model checks pages 1 to 48, so broken metadata cannot reach the user.
    broken = FakeRetriever([chunk("c001", page=0)])
    client = TestClient(create_app(broken, fake_llm()), raise_server_exceptions=False)
    assert ask(client, {"question": "q"}).status_code == 500


# ---------------------------------------------------------------- input checks

@pytest.mark.parametrize("body, says", [
    ({"question": ""}, "empty"),
    ({"question": "   \n\t "}, "empty"),
    ({}, 'needs a "question"'),
    ({"q": "What is ridge?"}, 'needs a "question"'),
    ({"question": 42}, "must be text"),
    ({"question": None}, "must be text"),
    ({"question": "x" * (MAX_QUESTION_CHARS + 1)}, "too long"),
])
def test_bad_input_is_refused_with_a_clear_message(body, says):
    llm_calls = fake_llm()
    resp = ask(client_for(generate=llm_calls), body)
    assert resp.status_code == 422
    assert says in resp.json()["detail"]
    assert llm_calls.calls == []  # no tokens spent on a bad request


def test_a_body_that_is_not_json_is_refused():
    with client_for() as client:
        resp = client.post("/ask", content="question=hi", headers={"content-type": "application/json"})
    assert resp.status_code == 422
    assert resp.json() == {"detail": "The request body is not valid JSON."}


def test_a_question_at_the_length_limit_is_accepted():
    resp = ask(client_for(), {"question": "x" * MAX_QUESTION_CHARS})
    assert resp.status_code == 200


# ---------------------------------------------------------------- failures

def test_an_llm_error_is_a_502_without_the_providers_text():
    secret = llm.LLMError("groq m: HTTP 500: organization org_123 broke")
    resp = ask(client_for(generate=raising(secret)), {"question": "What is ridge?"})
    assert resp.status_code == 502
    assert resp.json() == {"detail": LLM_FAILED_MESSAGE}
    assert "org_123" not in resp.text


def test_a_prompt_too_large_is_a_502_that_does_not_say_try_again():
    too_big = llm.PromptTooLarge("groq m: HTTP 413: Request too large in org_123")
    resp = ask(client_for(generate=raising(too_big)), {"question": "What is ridge?"})
    assert resp.status_code == 502
    assert resp.json() == {"detail": TOO_LARGE_MESSAGE}
    assert "try again" not in resp.text and "org_123" not in resp.text


def test_a_malformed_llm_reply_is_a_502():
    resp = ask(client_for(generate=fake_llm(raw="not json")), {"question": "What is ridge?"})
    assert resp.status_code == 502


def test_a_rate_limit_is_a_429_with_retry_after():
    limited = llm.RateLimited("groq m: HTTP 429: tokens per day, org_123", retry_after=432.5)
    resp = ask(client_for(generate=raising(limited)), {"question": "What is ridge?"})
    assert resp.status_code == 429
    assert resp.headers["retry-after"] == "433"
    assert resp.json() == {"detail": "The language model's rate limit was reached. "
                                     "Please try again in about 8 minutes."}


def test_a_rate_limit_without_a_known_wait_has_no_retry_after():
    resp = ask(client_for(generate=raising(llm.RateLimited("429"))), {"question": "What is ridge?"})
    assert resp.status_code == 429
    assert "retry-after" not in resp.headers
    assert "try again later" in resp.json()["detail"]


def test_an_unreadable_chunks_file_gives_503_but_the_server_still_starts(tmp_path):
    bad = tmp_path / "chunks.json"
    bad.write_text("{not json", encoding="utf-8")
    llm_calls = fake_llm()
    app = create_app(generate=llm_calls, make_retriever=lambda: Retriever(chunks_path=bad))
    resp = ask(TestClient(app), {"question": "What is ridge?"})
    assert resp.status_code == 503
    assert resp.json() == {"detail": NOT_READY_MESSAGE}
    assert llm_calls.calls == []


def test_a_missing_index_folder_gives_503(tmp_path):
    good_chunks = tmp_path / "chunks.json"
    good_chunks.write_text(json.dumps({"chunks": [{"id": "c001", "pieces": ["x"]}]}), encoding="utf-8")
    app = create_app(make_retriever=lambda: Retriever(good_chunks, chroma_dir=tmp_path / "none"))
    assert ask(TestClient(app), {"question": "q"}).status_code == 503


def test_the_retriever_is_built_once_at_startup_not_per_question():
    built = []

    def make():
        built.append(1)
        return FakeRetriever()
    with TestClient(create_app(generate=fake_llm(), make_retriever=make)) as client:
        for _ in range(3):
            assert client.post("/ask", json={"question": "q"}).status_code == 200
    assert built == [1]
