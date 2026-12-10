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


def fake_llm(status="answered", text="An answer.", ids=("c001",), raw=None, calculation=None):
    calls = []

    def generate(prompt, json_schema=None):
        calls.append({"prompt": prompt, "schema": json_schema})
        return raw if raw is not None else json.dumps(
            {"status": status, "answer": text, "used_chunk_ids": list(ids),
             "calculation": calculation})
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


def long_chunk(id_, chars):
    return chunk(id_, "figure", f"Figure {id_}", text="x" * chars)


def test_chunks_over_the_size_limit_are_dropped_from_the_bottom():
    chunks = [long_chunk(f"c{i:03}", 4000) for i in range(1, 7)]  # about 24,000 characters
    kept = A.fit_limit(chunks)
    assert [c["id"] for c in kept] == ["c001", "c002", "c003"]
    assert sum(len(A._excerpt(c)) + 2 for c in kept) <= A.MAX_EXCERPT_CHARS


def test_the_size_limit_keeps_the_best_chunk_and_the_added_section_formulas():
    best = [long_chunk("c001", 20_000), long_chunk("c002", 100)]
    formula = chunk("c047", "formula", "Equation 2.2.1", 11)  # added after the k best
    assert [c["id"] for c in A.fit_limit(best + [formula], k=2)] == ["c001", "c047"]


def test_chunks_within_the_limit_are_all_sent_and_the_prompt_shows_only_those():
    assert A.fit_limit(CHUNKS) == CHUNKS
    retriever, llm = FakeRetriever([long_chunk(f"c{i:03}", 6000) for i in range(1, 5)]), fake_llm()
    A.answer("q", retriever, llm)
    prompt = llm.calls[0]["prompt"]
    assert "[c002]" in prompt and "[c003]" not in prompt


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


# ---------------------------------------------------------------- Stage 5: calculations

HOUSE = chunk("c075", text="A model for house prices (in thousands of dollars) is fitted on area "
              "and age. It learns an intercept of 40, a weight of 2.1 on area in square metres, "
              "and a weight of −1.5 on age in years.", page=16, section="3.2 Fitting by Least Squares")
HOUSE_CALC = {"expression": "intercept + area_weight * area + age_weight * age",
              "result_name": "predicted price", "unit": "thousand dollars",
              "values": [{"name": "intercept", "role": "constant", "meaning": "intercept", "value": 40},
                         {"name": "area_weight", "role": "constant", "meaning": "weight on area", "value": 2.1},
                         {"name": "area", "role": "input", "meaning": "area in m^2", "value": 70},
                         {"name": "age_weight", "role": "constant", "meaning": "weight on age", "value": -1.5},
                         {"name": "age", "role": "input", "meaning": "age in years", "value": 5}]}


def test_a_calculation_is_computed_by_python_and_the_working_is_added():
    llm = fake_llm(text="I used the house-price model from the book's worked example.",
                   ids=["c075"], calculation=HOUSE_CALC)
    result = A.answer("House-price model: 70 m², 5 years old. Price?", FakeRetriever([HOUSE]), llm)
    assert result.calc.status == "computed" and result.calc.result == pytest.approx(179.5)
    assert result.answer.startswith("I used the house-price model")
    assert "Working: 40 + 2.1 × 70 + (−1.5) × 5 = 179.5" in result.answer
    assert result.sources == [{"section": "3.2 Fitting by Least Squares", "page": 16,
                               "type": "text", "label": ""}]


def test_book_numbers_must_be_in_a_cited_chunk_not_just_a_shown_one():
    # The house chunk was shown but not cited, so 40, 2.1 and −1.5 cannot be traced.
    llm = fake_llm(ids=["c001"], calculation=HOUSE_CALC)
    result = A.answer("House-price model: 70 m², 5 years old. Price?",
                      FakeRetriever([CHUNKS[0], HOUSE]), llm)
    assert result.calc.status == "rejected"
    assert "179.5" not in result.answer


def test_a_missing_value_gives_a_clear_message_and_keeps_the_formulas_source():
    calc = json.loads(json.dumps(HOUSE_CALC))
    calc["values"][2]["value"] = None
    result = A.answer("House-price model: 5 years old. Price?", FakeRetriever([HOUSE]),
                      fake_llm(ids=["c075"], calculation=calc))
    assert result.calc.status == "missing_input"
    assert "area in m^2" in result.answer
    assert result.sources[0]["page"] == 16


def test_no_calculation_leaves_the_answer_alone():
    result = A.answer("q", FakeRetriever(), fake_llm(calculation=None))
    assert result.calc is None and result.answer == "An answer."


def test_a_refusal_ignores_any_calculation():
    result = A.answer("Adam update?", FakeRetriever([HOUSE]),
                      fake_llm("not_in_book", ids=[], calculation=HOUSE_CALC))
    assert result.response() == {"answer": A.NOT_IN_BOOK_MESSAGE, "sources": []}
    assert result.calc is None


@pytest.mark.parametrize("calculation", [
    "40 + 2",                                              # not an object
    {"values": []},                                        # no expression
    {"expression": "a", "values": "a=1"},                  # values not a list
    {"expression": "a", "values": [{"name": "a", "value": "1"}]},   # value is text
    {"expression": "a", "values": [{"name": "a", "value": True}]},  # value is a boolean
    {"expression": "a", "values": [{"value": 1}]},         # no name
])
def test_a_malformed_calculation_is_an_llm_error(calculation):
    with pytest.raises(LLMError):
        A.answer("q", FakeRetriever(), fake_llm(calculation=calculation))


def test_the_schema_and_rules_ask_for_a_calculation_plan_not_a_result():
    assert "calculation" in A.REPLY_SCHEMA["properties"]
    assert "do NOT do any\n   arithmetic yourself" in A.RULES


def test_the_llms_own_arithmetic_is_replaced_when_it_cannot_be_traced():
    llm = fake_llm(text="The house costs 185 thousand dollars.", ids=["c075"], calculation=HOUSE_CALC)
    result = A.answer("House-price model: 70 m², 5 years old. Price?", FakeRetriever([HOUSE]), llm)
    assert "185" not in result.answer
    assert result.answer.startswith(A.CALC_INTRO)
    assert "Result: predicted price = 179.5 thousand dollars" in result.answer
    assert "185" in result.note


def test_the_llms_sentence_stays_when_its_numbers_agree():
    llm = fake_llm(text="The model gives about 180 thousand dollars.", ids=["c075"], calculation=HOUSE_CALC)
    result = A.answer("House-price model: 70 m², 5 years old. Price?", FakeRetriever([HOUSE]), llm)
    assert result.answer.startswith("The model gives about 180")


# ---------------------------------------------------------------- inputs versus the book's example

HOUSE_EXAMPLE = chunk("c075", text="Worked Example: Reading a fitted model\nA model for house prices "
                      "(in thousands of dollars) is fitted on area and age. It learns an intercept of 40, "
                      "a weight of 2.1 on area in square metres, and a weight of −1.5 on age in years. "
                      "A 100 m^2 house aged 20 years is therefore predicted at 40 + 210 − 30 = 220 "
                      "thousand dollars.", page=16, section="3.2 Fitting by Least Squares")
MEDICAL = chunk("c048", text="Worked Example: A medical test\nA disease affects 1% of a population. "
                "A test detects it in 95% of people who have it, but also wrongly signals it in 5% of "
                "people who do not.", page=11, section="2.2 Probability and Uncertainty")


def house_plan(area, age, area_role="input"):
    return {"expression": "intercept + area_weight * area + age_weight * age",
            "result_name": "predicted price", "unit": "thousand dollars",
            "values": [{"name": "intercept", "role": "constant", "meaning": "intercept", "value": 40},
                       {"name": "area_weight", "role": "constant", "meaning": "weight on area", "value": 2.1},
                       {"name": "area", "role": area_role, "meaning": "area in m^2", "value": area},
                       {"name": "age_weight", "role": "constant", "meaning": "weight on age", "value": -1.5},
                       {"name": "age", "role": "input", "meaning": "age in years", "value": age}]}


def medical_plan(rate_role="constant"):
    return {"expression": "sens * prev / (sens * prev + fpr * (1 - prev))",
            "result_name": "fraction of positives that are true cases", "unit": "",
            "values": [{"name": "sens", "role": rate_role, "meaning": "detection rate", "value": 0.95},
                       {"name": "prev", "role": "input", "meaning": "prevalence", "value": 0.1},
                       {"name": "fpr", "role": rate_role, "meaning": "false alarm rate", "value": 0.05}]}


def ask(question, plan, chunks):
    return A.answer(question, FakeRetriever(chunks),
                    fake_llm(text="", ids=[c["id"] for c in chunks], calculation=plan))


def test_a_new_case_may_not_borrow_the_examples_inputs():
    # The LLM fills the area and age from the worked example; the question gives neither.
    result = ask("What would a large new house cost?", house_plan(100, 20), [HOUSE_EXAMPLE])
    assert result.calc.status == "missing_input" and result.calc.result is None
    assert "area in m^2 (the book's example uses 100" in result.answer
    assert "age in years (the book's example uses 20" in result.answer
    assert "Result:" not in result.answer


def test_a_question_about_the_books_example_may_use_its_inputs():
    result = ask("In the book's worked example, what price does the model predict for the house?",
                 house_plan(100, 20), [HOUSE_EXAMPLE])
    assert result.calc.status == "computed" and result.calc.result == pytest.approx(220)
    assert "- area = 100 (area in m^2; from the book's example)" in result.answer


def test_the_books_example_house_with_one_value_changed():
    result = ask("What would the book's example house cost if it were 10 years old?",
                 house_plan(100, 10), [HOUSE_EXAMPLE])
    assert result.calc.status == "computed" and result.calc.result == pytest.approx(235)
    assert "- age = 10 (age in years; from your question)" in result.answer


@pytest.mark.parametrize("rate_role", ["constant", "input"])
def test_the_medical_test_example_with_a_new_prevalence(rate_role):
    # Rates labelled either way are fine: the question names the book's example.
    question = ("In the book's medical-test example, what fraction of positive results are "
                "true cases if the disease affects 10% of people?")
    result = ask(question, medical_plan(rate_role), [MEDICAL])
    assert result.calc.status == "computed" and result.calc.result == pytest.approx(0.678571, abs=1e-6)


def test_book_rates_labelled_input_are_asked_for_when_the_example_is_not_named():
    # Strict on purpose: without "the ... example", book values for inputs are not used.
    result = ask("A disease affects 10% of people. What fraction of positive tests are true cases?",
                 medical_plan("input"), [MEDICAL])
    assert result.calc.status == "missing_input"


def test_known_weakness_an_input_labelled_constant_is_not_caught():
    # Recorded in notes/known-limitations-calc.md. If this starts failing, update that note.
    result = ask("What would a large new house cost?", house_plan(100, 20, area_role="constant"),
                 [HOUSE_EXAMPLE])
    assert result.calc.status == "missing_input"          # the age is still caught...
    result = ask("What would a 15-year-old house cost?", house_plan(100, 15, area_role="constant"),
                 [HOUSE_EXAMPLE])
    assert result.calc.status == "computed"               # ...but the mislabelled area is used


@pytest.mark.parametrize("role", [None, "variable", ""])
def test_a_missing_or_unknown_role_counts_as_an_input(role):
    plan = house_plan(100, 20)
    plan["values"][2]["role"] = role
    plan["values"][4]["role"] = "constant"  # so only the area can trigger the check
    result = ask("What would a large new house cost?", plan, [HOUSE_EXAMPLE])
    assert result.calc.status == "missing_input" and "area in m^2" in result.answer
