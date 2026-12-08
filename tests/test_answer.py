"""Stage 4 checks for answering, with a fake search and a fake LLM.

These test what code decides (sources, refusals, bad replies), not answer quality.
Answer quality is checked live by ``python -m tests.answer_check``.
"""

import json

import pytest

from app import answer as A
from app.llm import LLMError


def chunk(id_, type_="text", label="", page=5, pages=None, section="1.1 Intro", text="Some text."):
    return {"id": id_, "type": type_, "label": label, "page": page, "pages": pages or [page],
            "section": section, "kind": "paragraph", "title": "", "text": text}


CHUNKS = [chunk("c001", text="A baseline is the simplest model."),
          chunk("c002", "table", "Table 3.5.1", 18, section="3.5 Regularisation"),
          chunk("c003", text="Monitor for drift.", page=47, pages=[47, 48], section="A.2 Project Checklist"),
          chunk("c004", "formula", "Equation 4.1.1", 20, section="4.1 Logistic Regression")]


class FakeRetriever:
    def __init__(self, chunks=CHUNKS):
        self.chunks, self.asked = chunks, []

    def search(self, question, k):
        self.asked.append((question, k))
        return self.chunks[:k]


def fake_llm(status="answered", text="An answer.", ids=("c001",), raw=None):
    calls = []

    def generate(prompt, json_schema=None):
        calls.append({"prompt": prompt, "schema": json_schema})
        return raw if raw is not None else json.dumps(
            {"status": status, "answer": text, "used_chunk_ids": list(ids)})
    generate.calls = calls
    return generate


def test_sources_come_from_metadata_in_the_llms_order():
    result = A.answer("q", FakeRetriever(), fake_llm(ids=["c002", "c001"]))
    assert result.response() == {"answer": "An answer.", "sources": [
        {"section": "3.5 Regularisation", "page": 18, "type": "table", "label": "Table 3.5.1"},
        {"section": "1.1 Intro", "page": 5, "type": "text", "label": ""}]}


def test_a_chunk_across_a_page_break_gives_one_source_per_page():
    sources = A.answer("q", FakeRetriever(), fake_llm(ids=["c003"])).sources
    assert [s["page"] for s in sources] == [47, 48]


def test_a_formula_source_has_an_empty_label_and_the_formulas_page():
    formula = chunk("c009", "formula", "Equation 2.2.1", 11, pages=[11, 12])
    assert A.sources_for([formula]) == [
        {"section": "1.1 Intro", "page": 11, "type": "formula", "label": ""}]


def test_repeated_ids_and_identical_sources_appear_once():
    twin = chunk("c005")  # same section, page, type and label as c001
    result = A.answer("q", FakeRetriever(CHUNKS + [twin]), fake_llm(ids=["c001", "c001", "c005"]))
    assert result.used_ids == ["c001", "c005"]
    assert len(result.sources) == 1


def test_not_in_book_gives_the_fixed_message_and_no_sources():
    # Even if the LLM adds general knowledge or ids, none of it is returned.
    llm = fake_llm("not_in_book", "Not covered, but SMOTE interpolates neighbours.", ["c001"])
    result = A.answer("How does SMOTE work?", FakeRetriever(), llm)
    assert result.response() == {"answer": A.NOT_IN_BOOK_MESSAGE, "sources": []}


def test_false_premise_keeps_its_correction_and_sources():
    result = A.answer("Why does ridge zero weights?", FakeRetriever(),
                      fake_llm("false_premise", "No, only lasso does.", ["c002"]))
    assert result.status == "false_premise"
    assert result.answer == "No, only lasso does."
    assert result.sources[0]["label"] == "Table 3.5.1"


def test_ids_the_llm_was_not_shown_are_dropped():
    result = A.answer("q", FakeRetriever(), fake_llm(ids=["c999", "c002"]))
    assert result.used_ids == ["c002"]
    assert "c999" in result.note


@pytest.mark.parametrize("ids", [[], ["c999"]])
def test_an_answer_citing_nothing_shown_becomes_a_refusal(ids):
    result = A.answer("q", FakeRetriever(), fake_llm(ids=ids))
    assert result.response() == {"answer": A.NOT_IN_BOOK_MESSAGE, "sources": []}
    assert result.note


@pytest.mark.parametrize("raw", ["not json", '{"status": "answered"}', '["a list"]',
                                 '{"status": "maybe", "answer": "x", "used_chunk_ids": []}',
                                 '{"status": "answered", "answer": 3, "used_chunk_ids": []}'])
def test_a_malformed_reply_is_an_llm_error(raw):
    with pytest.raises(LLMError):
        A.answer("q", FakeRetriever(), fake_llm(raw=raw))


def test_chunk_ids_written_into_the_answer_are_removed():
    # Seen live: "...observed frequencies (c106). Naïve Bayes ... overconfident (c170)."
    text = "Calibration matters (c106). It is overconfident [c170, c165]. See Table 3.5.1 (page 18)."
    result = A.answer("q", FakeRetriever(), fake_llm(text=text))
    assert result.answer == "Calibration matters. It is overconfident. See Table 3.5.1 (page 18)."


def test_an_empty_answer_is_an_llm_error():
    with pytest.raises(LLMError):
        A.answer("q", FakeRetriever(), fake_llm(text="  "))


def test_fifteen_chunks_are_requested_and_all_appear_in_the_prompt():
    retriever, llm = FakeRetriever(), fake_llm()
    A.answer("  Is ridge sparse?  ", retriever, llm)
    assert retriever.asked == [("  Is ridge sparse?  ", 15)]
    prompt = llm.calls[0]["prompt"]
    assert llm.calls[0]["schema"] == A.REPLY_SCHEMA
    for c in CHUNKS:
        assert f"[{c['id']}]" in prompt and c["text"] in prompt
    assert "pages 47-48" in prompt and "Table 3.5.1" in prompt
    assert prompt.rstrip().endswith("Is ridge sparse?\n\nReply with JSON only.")


def test_json_mode_is_sent_to_gemini():
    class Client:
        def post(self, url, headers, json):
            self.body = json

            class Resp:
                status_code = 200

                @staticmethod
                def json():
                    return {"candidates": [{"finishReason": "STOP",
                                            "content": {"parts": [{"text": "{}"}]}}]}
            return Resp()

    from app.llm import Settings, generate
    client = Client()
    generate("p", json_schema=A.REPLY_SCHEMA, settings=Settings("k", "m"), client=client)
    config = client.body["generationConfig"]
    assert config["responseMimeType"] == "application/json"
    assert config["responseSchema"] == A.REPLY_SCHEMA
