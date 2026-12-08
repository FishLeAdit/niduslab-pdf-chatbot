"""Stage 5: do the arithmetic in Python, never in the LLM.

The LLM picks the book's formula and writes it as an expression with named
variables ("intercept + area_weight * area"), plus a value for each name. This
module then:

1. checks that every number it was given appears in the question or in an
   excerpt the LLM cited, so a guessed value or a sum the LLM worked out itself
   is caught. A value the LLM labels "input" (it describes the user's case, such
   as a house's area) must be in the question itself, unless the question asks
   about the book's own example; otherwise the user is asked for it;
2. evaluates the expression with a small parser built on Python's `ast` module.
   It allows only numbers, the variable names, + - * / **, brackets and a few
   listed functions. Nothing is ever passed to eval();
3. writes the working: the formula, the values and where each came from, the
   substitution and the result.
"""

from __future__ import annotations

import ast
import math
import re
from dataclasses import dataclass

MAX_EXPRESSION = 300  # characters; a book formula is far shorter

FUNCTIONS = {"exp": math.exp, "log": math.log, "sqrt": math.sqrt, "abs": abs}
CONSTANTS = {"e": math.e, "pi": math.pi}
BINARY = {ast.Add: (lambda a, b: a + b, "+", 1), ast.Sub: (lambda a, b: a - b, "−", 1),
          ast.Mult: (lambda a, b: a * b, "×", 2), ast.Div: (lambda a, b: a / b, "/", 2),
          ast.Pow: (lambda a, b: a ** b, "^", 4)}
UNARY = {ast.USub: (lambda a: -a, "−"), ast.UAdd: (lambda a: a, "+")}
UNARY_RANK, ATOM_RANK = 3, 5

# Numbers that are part of a formula's shape, like the 1s in 1 / (1 + e^(−z)) or
# 1 − p, may be typed into the expression without appearing in the text. So may a
# 2 used as a power (a square). Any other number typed into the expression must be
# traced like a value: a 2 elsewhere could be a sum the LLM did itself (exp(−2)),
# and 100 is also the worked example's house area.
STRUCTURAL = {0.0, 1.0}
STRUCTURAL_POWERS = {2.0}


def untraced_literals(tree: ast.expr, known: set[float]) -> list[float]:
    """Numbers typed into the expression that are neither structural nor in `known`."""
    powers = {id(n.right) for n in ast.walk(tree) if isinstance(n, ast.BinOp)
              and isinstance(n.op, ast.Pow) and isinstance(n.right, ast.Constant)}
    bad = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant):
            x = float(node.value)
            if x in STRUCTURAL or (id(node) in powers and x in STRUCTURAL_POWERS):
                continue
            if not is_in(x, known):
                bad.append(x)
    return sorted(set(bad))

# What the LLM may write instead of Python's operators.
SYMBOLS = {"−": "-", "×": "*", "·": "*", "÷": "/", "^": "**"}


class CalcError(Exception):
    """The expression is not allowed, or cannot be evaluated."""


# ---------------------------------------------------------------- evaluating

def parse(expression: str) -> ast.expr:
    """Parse an expression, refusing anything but plain arithmetic."""
    if len(expression) > MAX_EXPRESSION:
        raise CalcError(f"The expression is longer than {MAX_EXPRESSION} characters.")
    for symbol, python in SYMBOLS.items():
        expression = expression.replace(symbol, python)
    try:
        tree = ast.parse(expression.strip(), mode="eval").body
    except SyntaxError as exc:
        raise CalcError(f"The expression {expression!r} is not valid arithmetic.") from exc
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if (not isinstance(node.func, ast.Name) or node.func.id not in FUNCTIONS
                    or len(node.args) != 1 or node.keywords):
                raise CalcError(f"Only these functions are allowed, with one argument each: "
                                f"{', '.join(FUNCTIONS)}.")
        elif isinstance(node, ast.Constant):
            if type(node.value) not in (int, float):
                raise CalcError(f"{node.value!r} is not a number.")
        elif isinstance(node, ast.BinOp):
            if type(node.op) not in BINARY:
                raise CalcError("Only + − × / and powers are allowed.")
        elif isinstance(node, ast.UnaryOp):
            if type(node.op) not in UNARY:
                raise CalcError("Only + − × / and powers are allowed.")
        elif not isinstance(node, (ast.Name, ast.Load) + tuple(BINARY) + tuple(UNARY)):
            raise CalcError(f"{type(node).__name__} is not allowed in a calculation.")
    return tree


def names_in(tree: ast.expr) -> list[str]:
    """Variable names used, in order of first use (not functions or e, pi)."""
    names = [n.id for n in ast.walk(tree) if isinstance(n, ast.Name)
             and n.id not in CONSTANTS and n.id not in FUNCTIONS]
    return list(dict.fromkeys(names))


def evaluate(tree: ast.expr, values: dict[str, float]) -> float:
    """Compute the expression. Every number is a float, so a huge power
    overflows at once instead of building a giant integer."""
    def ev(node) -> float:
        if isinstance(node, ast.Constant):
            return float(node.value)
        if isinstance(node, ast.Name):
            if node.id in values:
                return float(values[node.id])
            if node.id in CONSTANTS:
                return CONSTANTS[node.id]
            raise CalcError(f"No value was given for {node.id!r}.")
        if isinstance(node, ast.UnaryOp):
            return UNARY[type(node.op)][0](ev(node.operand))
        if isinstance(node, ast.BinOp):
            return BINARY[type(node.op)][0](ev(node.left), ev(node.right))
        if isinstance(node, ast.Call):
            return float(FUNCTIONS[node.func.id](ev(node.args[0])))
        raise CalcError(f"{type(node).__name__} is not allowed in a calculation.")

    try:
        result = ev(tree)
    except ZeroDivisionError as exc:
        raise CalcError("The calculation divides by zero.") from exc
    except (OverflowError, ValueError, TypeError) as exc:
        # exp(1000), log(0), sqrt(−1); (−8) ** 0.5 is complex, which then fails in exp() or float()
        raise CalcError(f"The calculation has no real result ({exc}).") from exc
    if isinstance(result, complex) or not math.isfinite(result):
        raise CalcError("The calculation has no finite result.")
    return result


# ---------------------------------------------------------------- writing it out

def fmt(x: float) -> str:
    """A number as a reader expects it: 40, 2.1, −1.5, 0.880797."""
    if x == int(x) and abs(x) < 1e15:
        text = str(int(x))
    else:
        text = format(x, ".6g")
        if "e" in text:
            text = format(x, ".2f") if abs(x) >= 1 else format(x, ".10f").rstrip("0")
    return text.replace("-", "−")


def render(tree: ast.expr, values: dict[str, float] | None = None) -> str:
    """The expression in the book's style (× and −), with brackets only where
    needed. Given `values`, each variable is replaced by its number."""
    def r(node) -> tuple[str, int]:  # (text, rank: higher binds tighter)
        if isinstance(node, ast.Constant) or (isinstance(node, ast.Name) and values
                                              and node.id in values):
            x = float(node.value if isinstance(node, ast.Constant) else values[node.id])
            return (f"({fmt(x)})" if x < 0 else fmt(x)), ATOM_RANK
        if isinstance(node, ast.Name):
            return ("π" if node.id == "pi" else node.id), ATOM_RANK
        if isinstance(node, ast.Call):
            return f"{node.func.id}({r(node.args[0])[0]})", ATOM_RANK
        if isinstance(node, ast.UnaryOp):
            text, rank = r(node.operand)
            return UNARY[type(node.op)][1] + (text if rank > UNARY_RANK else f"({text})"), UNARY_RANK
        _, symbol, rank = BINARY[type(node.op)]
        left, lrank = r(node.left)
        right, rrank = r(node.right)
        power = isinstance(node.op, ast.Pow)
        # a ** b ** c groups from the right; a − (b − c) and a / (b / c) keep their brackets
        if lrank < rank or (power and lrank == rank):
            left = f"({left})"
        if rrank < rank or (rrank == rank and not power and isinstance(node.op, (ast.Sub, ast.Div))):
            right = f"({right})"
        return (f"{left}^{right}" if power else f"{left} {symbol} {right}"), rank

    return r(tree)[0]


# ---------------------------------------------------------------- where numbers come from

NUMBER_RE = re.compile(r"(?<![\w.])(\d{1,3}(?:[ ,   ]\d{3}(?!\d))+|\d+(?:\.\d+)?|\.\d+)"
                       r"(\s?%|k\b)?")
WORDS = {w: float(i) for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen twenty".split())}
WORDS.update({w: float(10 * i) for i, w in enumerate(
    "thirty forty fifty sixty seventy eighty ninety".split(), start=3)})
WORDS.update(hundred=100.0, thousand=1000.0, half=0.5)
WORD_RE = re.compile(r"\b(" + "|".join(WORDS) + r")\b", re.IGNORECASE)


def numbers_in(text: str) -> set[float]:
    """Every number written in a text, as absolute values.

    "95%" also counts as 0.95, "40k" as 40 000, "10 000" and "179,500" as one
    number each, and number words such as "five" as digits. Signs are dropped:
    "subtracts 1.5" and "a weight of −1.5" describe the same number.
    """
    found: set[float] = set()
    for match in NUMBER_RE.finditer(text):
        digits, suffix = match.group(1), (match.group(2) or "").strip()
        value = float(re.sub(r"[ ,   ]", "", digits))
        found.add(value)
        if suffix == "%":
            found.add(value / 100)
        elif suffix == "k":
            found.add(value * 1000)
    found.update(WORDS[w.lower()] for w in WORD_RE.findall(text))
    return found


def is_in(value: float, numbers: set[float]) -> bool:
    return any(math.isclose(abs(value), n, rel_tol=1e-9, abs_tol=1e-12) for n in numbers)


# "Equation 2.2.1", "Table 3.5.1", "page 16": names, not quantities.
REFERENCE_RE = re.compile(r"\b(?:Equation|Table|Figure|Definition|Section|Chapter|pages?)\s+"
                          r"[A-Z]?\d+(?:[.\-–]\d+)*", re.IGNORECASE)


def untraced_numbers(text: str, known: set[float], result: float | None) -> list[str]:
    """Numbers in the LLM's own sentence that come from neither the question, the
    cited excerpts (`known`) nor Python's result. A rounded result counts: "0.88"
    or "88%" for 0.880797."""
    bad = []
    for match in NUMBER_RE.finditer(REFERENCE_RE.sub(" ", text)):
        if any(is_in(v, known) for v in numbers_in(match.group(0))):
            continue
        digits, percent = match.group(1), "%" in (match.group(2) or "")
        written = float(re.sub(r"[ ,   ]", "", digits))
        decimals = len(digits.split(".")[1]) if "." in digits else 0
        if result is not None and abs(written - abs(result) * (100 if percent else 1)) \
                <= 0.5 * 10 ** -decimals + 1e-9:
            continue
        bad.append(match.group(0).strip())
    return bad


# "the book's example house", "In the book's worked example", "the medical-test example";
# not "for example" or "give an example".
EXAMPLE_REF_RE = re.compile(r"\b(?:the|book[’']s|worked)\s+(?:[\w’'-]+\s+){0,2}examples?\b",
                            re.IGNORECASE)


def refers_to_book_example(question: str) -> bool:
    """Whether the question explicitly asks about the book's own example. Narrow on
    purpose: when it is unclear, the user is asked for the value instead."""
    return bool(EXAMPLE_REF_RE.search(re.sub(r"\bfor example\b", " ", question, flags=re.IGNORECASE)))


# ---------------------------------------------------------------- the whole step

COMPUTED, MISSING_INPUT, REJECTED = "computed", "missing_input", "rejected"


@dataclass
class Outcome:
    status: str  # computed, missing_input or rejected
    text: str    # what is added to the answer
    result: float | None = None
    detail: str = ""  # for logs and the test runner, not for the reader


def run(calc: dict, question: str, cited_text: str) -> Outcome:
    """Check the LLM's calculation plan, compute it and write the working.

    `calc` is the checked "calculation" object from the LLM's reply. `cited_text`
    is the text of the excerpts the LLM cited: book numbers must appear there.
    """
    try:
        tree = parse(calc["expression"])
    except CalcError as exc:
        return Outcome(REJECTED, "I found the formula in the book but could not compute it, "
                       "so I give no number.", detail=str(exc))
    names = names_in(tree)  # e, pi and function names are never variables, even if given a value
    given = {v["name"]: v for v in calc["values"] if v["name"] in names}
    in_question, in_book = numbers_in(question), numbers_in(cited_text)

    # An input describes the user's case, so it must come from the question, unless
    # the question asks about the book's own example. If in doubt, ask for it.
    about_example = refers_to_book_example(question)
    missing = [n for n in names if n not in given or given[n]["value"] is None]
    borrowed = [n for n in names if n not in missing and given[n].get("role", "input") != "constant"
                and not about_example and not is_in(given[n]["value"], in_question)
                and is_in(given[n]["value"], in_book)]  # in neither: refused below as untraced
    if missing or borrowed:
        needed = [given[n]["meaning"] or n if n in given else n for n in missing]
        needed += [f"{given[n]['meaning'] or n} (the book's example uses {fmt(given[n]['value'])}, "
                   "but that describes the book's case, not yours)" for n in borrowed]
        count = len(needed)
        return Outcome(MISSING_INPUT, f"To calculate this with the book's formula I also need: "
                       f"{'; '.join(needed)}. Your question does not give "
                       f"{'it' if count == 1 else 'them'}, and I will not guess. "
                       "Please ask again with the value included.",
                       detail=f"missing: {missing}" + (f", borrowed: {borrowed}" if borrowed else ""))

    unfound = [f"{n} = {fmt(given[n]['value'])}" for n in names
               if not is_in(given[n]["value"], in_question | in_book)]
    unfound += [fmt(x) for x in untraced_literals(tree, in_question | in_book)]
    if unfound:
        return Outcome(REJECTED, "I found the formula in the book, but these numbers are neither in "
                       f"your question nor in the book: {', '.join(unfound)}. I will not "
                       "calculate with numbers I cannot trace, so I give no result.",
                       detail=f"untraced: {unfound}")

    values = {n: float(given[n]["value"]) for n in names}
    try:
        result = evaluate(tree, values)
    except CalcError as exc:
        return Outcome(REJECTED, f"I could not compute this: {exc}", detail=str(exc))

    name = calc.get("result_name", "").strip() or "result"
    unit = calc.get("unit", "").strip()
    rows = []
    for n in names:
        meaning = given[n]["meaning"].strip()
        where = ("your question" if is_in(values[n], in_question)
                 else "the book" if given[n].get("role") == "constant" else "the book's example")
        rows.append(f"- {n} = {fmt(values[n])}" + (f" ({meaning}; from {where})" if meaning
                                                    else f" (from {where})"))
    text = "\n".join([f"Formula: {name} = {render(tree)}",
                      "Values:", *rows,
                      f"Working: {render(tree, values)} = {fmt(result)}",
                      f"Result: {name} = {fmt(result)}" + (f" {unit}" if unit else "")])
    return Outcome(COMPUTED, text, result)
