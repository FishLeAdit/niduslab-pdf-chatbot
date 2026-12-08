"""Stage 5 checks for app/calc.py: safe evaluation, number tracing, the working."""

import math

import pytest

from app import calc as C


def ev(expression, **values):
    return C.evaluate(C.parse(expression), values)


# ---------------------------------------------------------------- evaluating

def test_arithmetic_and_precedence():
    assert ev("40 + 2.1 * 70 - 1.5 * 5") == pytest.approx(179.5)
    assert ev("2 ** 3 ** 2") == 512          # powers group from the right, as in maths
    assert ev("-2 ** 2") == -4               # and bind tighter than a leading minus
    assert ev("(1 - 0.25) / 3") == pytest.approx(0.25)


def test_sigmoid_needs_exp_and_e():
    assert ev("1 / (1 + exp(-z))", z=0) == 0.5
    assert ev("1 / (1 + e ** (-z))", z=2) == pytest.approx(1 / (1 + math.exp(-2)))
    assert ev("log(odds)", odds=math.e) == pytest.approx(1)
    assert ev("sqrt(mse)", mse=16) == 4


def test_the_books_symbols_are_accepted():
    assert ev("w × x − b", w=2, x=3, b=1) == 5
    assert ev("a ÷ b", a=1, b=4) == 0.25
    assert ev("x^2", x=3) == 9               # ^ means a power, not Python's XOR


@pytest.mark.parametrize("expression", [
    "__import__('os').system('dir')",       # a call to something not listed
    "().__class__",                          # attribute access
    "open('x')",
    "exp(x, y)", "exp(x=1)",                 # wrong arguments
    "'a' * 3",                               # not a number
    "True + 1",                              # booleans are not numbers here
    "1j * 2",                                # complex
    "x if y else z", "[1, 2]", "lambda: 1", "x < 3", "x // 2", "x % 2", "a @ b",
    "x = 3", "1 +",                          # not an expression / not valid
    "1 + " * 200 + "1",                      # too long
])
def test_anything_but_plain_arithmetic_is_refused(expression):
    with pytest.raises(C.CalcError):
        C.parse(expression)


@pytest.mark.parametrize("expression, values", [
    ("a / b", {"a": 1, "b": 0}),
    ("log(x)", {"x": 0}),
    ("sqrt(x)", {"x": -1}),
    ("exp(x)", {"x": 1000}),
    ("x ** 0.5 + 1", {"x": -8}),             # complex in Python; no real answer
    ("10 ** 10 ** 10", {}),                  # must overflow at once, not hang
    ("y + 1", {}),                           # no value for y
])
def test_impossible_calculations_raise_calcerror(expression, values):
    with pytest.raises(C.CalcError):
        ev(expression, **values)


# ---------------------------------------------------------------- writing it out

def test_render_uses_the_books_symbols_and_minimal_brackets():
    tree = C.parse("intercept + area_weight * area + age_weight * age")
    assert C.render(tree) == "intercept + area_weight × area + age_weight × age"
    values = {"intercept": 40, "area_weight": 2.1, "area": 70, "age_weight": -1.5, "age": 5}
    assert C.render(tree, values) == "40 + 2.1 × 70 + (−1.5) × 5"
    assert C.render(C.parse("1 / (1 + exp(-z))"), {"z": 2}) == "1 / (1 + exp(−2))"
    assert C.render(C.parse("1 / (1 + e ** (-z))")) == "1 / (1 + e^(−z))"
    assert C.render(C.parse("a - (b - c)")) == "a − (b − c)"
    assert C.render(C.parse("(a - b) - c")) == "a − b − c"
    assert C.render(C.parse("a / (b * c)")) == "a / (b × c)"
    assert C.render(C.parse("(a + b) ** 2")) == "(a + b)^2"


@pytest.mark.parametrize("x, text", [(40.0, "40"), (2.1, "2.1"), (-1.5, "−1.5"), (179.5, "179.5"),
                                     (1 / (1 + math.exp(-2)), "0.880797"), (1234567.891, "1234567.89"),
                                     (0.00001234, "0.00001234")])
def test_fmt(x, text):
    assert C.fmt(x) == text


# ---------------------------------------------------------------- where numbers come from

def test_numbers_in_reads_the_books_ways_of_writing_numbers():
    found = C.numbers_in("weight of −1.5; 95% of people; Out of 10 000 people; $2 100; "
                         "income above 40k; $179,500; five years; Equation 3.1.1")
    for x in (1.5, 95, 0.95, 10000, 2100, 40, 40000, 179500, 5, 3.1):
        assert C.is_in(x, found), x
    assert C.is_in(-1.5, found)              # signs are ignored
    assert not C.is_in(0.8, found)
    assert not C.is_in(10, found)            # "10 000" is one number, not 10 and 000
    assert not C.is_in(0.1, found)           # ".1" inside "3.1.1" is not a number


def test_a_thousands_group_must_be_exactly_three_digits():
    assert C.numbers_in("between 5 1000") == {5.0, 1000.0}


# ---------------------------------------------------------------- the whole step

HOUSE_BOOK = ("A model for house prices (in thousands of dollars) is fitted on area and age. "
              "It learns an intercept of 40, a weight of 2.1 on area in square metres, and a "
              "weight of −1.5 on age in years.")


def house(area=70, age=5, **extra):
    return {"expression": "intercept + area_weight * area + age_weight * age",
            "result_name": "predicted price", "unit": "thousand dollars",
            "values": [{"name": "intercept", "role": "constant", "meaning": "intercept", "value": 40},
                       {"name": "area_weight", "role": "constant", "meaning": "weight on area", "value": 2.1},
                       {"name": "area", "role": "input", "meaning": "area in m^2", "value": area},
                       {"name": "age_weight", "role": "constant", "meaning": "weight on age", "value": -1.5},
                       {"name": "age", "role": "input", "meaning": "age in years", "value": age}], **extra}


def test_mr_x_house_price():
    out = C.run(house(), "House-price model: 70 m², 5 years old. Price?", HOUSE_BOOK)
    assert out.status == C.COMPUTED
    assert out.result == pytest.approx(179.5)
    assert "Working: 40 + 2.1 × 70 + (−1.5) × 5 = 179.5" in out.text
    assert "Result: predicted price = 179.5 thousand dollars" in out.text
    assert "- area = 70 (area in m^2; from your question)" in out.text
    assert "- intercept = 40 (intercept; from the book)" in out.text


def test_a_missing_input_asks_instead_of_guessing():
    out = C.run(house(area=None), "House-price model: 5 years old. Price?", HOUSE_BOOK)
    assert out.status == C.MISSING_INPUT and out.result is None
    assert "area in m^2" in out.text and "will not guess" in out.text


def test_a_number_from_nowhere_is_refused():
    # The LLM claims an area of 100 that the question never gave and the cited text lacks.
    out = C.run(house(area=100), "House-price model: 5 years old. Price?", HOUSE_BOOK)
    assert out.status == C.REJECTED and out.result is None
    assert "area = 100" in out.text


def test_a_value_the_llm_worked_out_itself_is_refused():
    # 0.4 * 3 = 1.2 computed by the LLM instead of being written into the expression.
    calc = {"expression": "1 / (1 + exp(-z))", "result_name": "probability", "unit": "",
            "values": [{"name": "z", "role": "input", "meaning": "score", "value": 1.2}]}
    out = C.run(calc, "Weight 0.4, 3 late payments: probability?", "sigmoid(z) = 1 / (1 + e^(−z))")
    assert out.status == C.REJECTED and "z = 1.2" in out.text


def literal_calc(expression):
    return {"expression": expression, "result_name": "p", "unit": "",
            "values": [{"name": "x", "meaning": "", "value": 3}]}


@pytest.mark.parametrize("expression, untraced", [
    ("1 / (1 + exp(-1.2))", "1.2"),           # a score the LLM worked out itself
    ("1 / (1 + exp(-2))", "2"),               # a 2 that is not a power is traced too
    ("40 + 2.1 * 100 - 1.5 * x", "100"),      # 100 is not exempt: it is the example's area
    ("2 * x", "2"),
])
def test_numbers_typed_into_the_formula_are_traced(expression, untraced):
    out = C.run(literal_calc(expression), "x is 3", "intercept of 40, weight of 2.1, weight of −1.5")
    assert out.status == C.REJECTED and untraced in out.text


@pytest.mark.parametrize("expression", [
    "1 / (1 + exp(-x))",                       # the 1s in the sigmoid
    "1 - x", "x ** 2", "x ^ 2",                # 1 − p, a square
    "40 + 2.1 * x - 1.5 * x",                  # book numbers typed in, found in the cited text
])
def test_structural_or_traced_literals_are_allowed(expression):
    out = C.run(literal_calc(expression), "x is 3", "intercept of 40, weight of 2.1, weight of −1.5")
    assert out.status == C.COMPUTED


def test_a_percentage_may_be_given_as_a_decimal():
    calc = {"expression": "sens * prior", "result_name": "p", "unit": "",
            "values": [{"name": "sens", "role": "constant", "meaning": "", "value": 0.95},
                       {"name": "prior", "role": "constant", "meaning": "", "value": 0.01}]}
    out = C.run(calc, "q", "A disease affects 1% of a population. A test detects it in 95% ...")
    assert out.status == C.COMPUTED and out.result == pytest.approx(0.0095)


def test_a_bad_expression_or_a_division_by_zero_gives_no_number():
    assert C.run(house(expression="open('x')"), "70 5", HOUSE_BOOK).status == C.REJECTED
    calc = {"expression": "tp / (tp + fp)", "result_name": "precision", "unit": "",
            "values": [{"name": "tp", "meaning": "", "value": 0}, {"name": "fp", "meaning": "", "value": 0}]}
    out = C.run(calc, "0 true and 0 false positives", "")
    assert out.status == C.REJECTED and "divides by zero" in out.text


def test_a_value_given_for_e_is_ignored():
    calc = {"expression": "1 / (1 + e ** (-z))", "result_name": "p", "unit": "",
            "values": [{"name": "z", "meaning": "", "value": 0}, {"name": "e", "meaning": "", "value": 2.7}]}
    out = C.run(calc, "score of 0", "")
    assert out.status == C.COMPUTED and out.result == 0.5


# ---------------------------------------------------------------- numbers in the LLM's own sentence

def test_numbers_in_the_llms_sentence_must_be_traced():
    known = C.numbers_in("likelihood 0.9, prior 0.2, evidence 0.3")
    # Seen live: the LLM restated the arithmetic; every number is traceable, so it stays.
    text = "Using Bayes' theorem (Equation 2.2.1), the posterior is (0.9 × 0.2) / 0.3 = 0.6."
    assert C.untraced_numbers(text, known, 0.6) == []
    assert C.untraced_numbers("The posterior is 0.54.", known, 0.6) == ["0.54"]
    assert C.untraced_numbers("The posterior is 0.54.", known, None) == ["0.54"]


def test_a_rounded_result_or_a_percentage_counts_as_traced():
    assert C.untraced_numbers("about 0.88, or 88%", set(), 0.880797) == []
    assert C.untraced_numbers("about 0.87", set(), 0.880797) == ["0.87"]
    assert C.untraced_numbers("about 87%", set(), 0.880797) == ["87%"]


def test_references_are_not_quantities():
    assert C.untraced_numbers("See Equation 3.1.1, Table A.1.1 and page 16.", set(), None) == []


@pytest.mark.parametrize("question", [
    "In the book's worked example, what price does the model predict?",
    "What would the book's example house cost if it were 10 years old?",
    "In the book's medical-test example, what if 10% are ill?",
    "Using the example in the book, what is the price?",
    "What does the worked example predict?",
])
def test_explicit_references_to_the_books_example(question):
    assert C.refers_to_book_example(question)


@pytest.mark.parametrize("question", [
    "What would a large new house cost?",
    "Using the book's house-price model, what is the price of a 20-year-old house?",
    "Give an example of a house price from the model.",
    "For example, what would a 70 m² house cost?",
    "Using the model give an example price.",
])
def test_no_explicit_reference_means_inputs_must_come_from_the_question(question):
    assert not C.refers_to_book_example(question)
