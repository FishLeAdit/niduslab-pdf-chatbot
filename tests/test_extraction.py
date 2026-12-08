"""Stage 1 checks: the extraction must match the inventory in CLAUDE.md.

The inventory (labels and pages) is used here only to test extraction;
the app itself never contains it. The tests write to a temporary folder,
so they do not overwrite data/book.json.
"""

import re
from pathlib import Path

import pymupdf
import pytest

from ingest.extract import DEFAULT_PDF, extract, main
from ingest.layout import read_page

TABLE_PAGES = {
    "1.2.1": 6, "1.3.1": 7, "2.3.1": 13, "3.5.1": 18, "4.4.1": 22, "5.3.1": 25, "5.3.2": 26,
    "5.5.1": 28, "6.1.1": 30, "6.2.1": 31, "7.2.1": 35, "7.3.1": 36, "8.2.1": 40, "9.3.1": 46,
    "A.1.1": 47,
}
FIGURE_PAGES = {
    "1.5.1": 8, "2.2.1": 12, "2.3.1": 13, "3.2.1": 16, "3.3.1": 17, "3.4.1": 18, "4.1.1": 21,
    "5.2.1": 25, "5.3.1": 27, "5.5.1": 27, "6.1.1": 29, "7.1.1": 33, "7.1.2": 34, "7.3.1": 36,
    "8.1.1": 39, "8.2.1": 39, "9.1.1": 43, "9.3.1": 45,
}

@pytest.fixture(scope="module")
def blocks(tmp_path_factory):
    if not DEFAULT_PDF.is_file():
        pytest.skip("book PDF not in data/")
    out = tmp_path_factory.mktemp("extract")
    return extract(DEFAULT_PDF, out / "book.json", out / "figures", None)


@pytest.fixture(scope="module")
def raw_text():
    if not DEFAULT_PDF.is_file():
        pytest.skip("book PDF not in data/")
    with pymupdf.open(DEFAULT_PDF) as doc:
        return "\n".join(p.get_text() for p in doc)


def of_type(blocks, type_):
    return [b for b in blocks if b["type"] == type_]


def table(blocks, number):
    return next(b for b in blocks if b["label"] == f"Table {number}")


# ---------------------------------------------------------------- inventory

def test_all_15_tables_with_correct_pages(blocks):
    found = {b["label"].removeprefix("Table "): b["page"] for b in of_type(blocks, "table")}
    assert found == TABLE_PAGES


def test_all_18_figures_with_correct_pages(blocks):
    found = {b["label"].removeprefix("Figure "): b["page"] for b in of_type(blocks, "figure")}
    assert found == FIGURE_PAGES


def test_tables_and_figures_have_caption_and_matching_section(blocks):
    for b in of_type(blocks, "table") + of_type(blocks, "figure"):
        number = b["label"].split(" ", 1)[1]
        assert b["caption"], b["label"]
        # Figure 3.4.1 belongs to section "3.4 ...", even if it floats onto a later page.
        assert b["section"].startswith(number.rsplit(".", 1)[0] + " "), (b["label"], b["section"])


# ---------------------------------------------------------------- every block

def test_every_block_has_valid_page_type_and_section(blocks):
    for b in blocks:
        assert b["type"] in {"text", "table", "figure", "formula"}
        assert 1 <= b["page"] <= 48 and all(1 <= p <= 48 for p in b["pages"])
        assert b["section"].strip()
        assert b["text"].strip(), b["id"]


def test_running_headers_page_numbers_and_contents_removed(blocks):
    for b in blocks:
        assert "CHAPTER" not in b["text"], b["id"]  # running header, e.g. "CHAPTER 1 WHAT IS ..."
        assert ". . . ." not in b["text"], b["id"]  # dot leaders of the contents pages
    assert not any(b["section"] == "Contents" for b in blocks)


# ---------------------------------------------------------------- section names

@pytest.fixture(scope="module")
def contents_entries():
    """Entry names on the book's own Contents pages (PDF pages 3 and 4), in order."""
    if not DEFAULT_PDF.is_file():
        pytest.skip("book PDF not in data/")
    with pymupdf.open(DEFAULT_PDF) as doc:
        lines = [l.text for n in (2, 3) for l in read_page(doc[n]).lines]
    # strip the dot leaders and the page number at the end of each line
    return [re.sub(r"(\s*\.)*\s+\d+$", "", t) for t in lines if re.search(r"\s\d+$", t)]


def test_section_names_match_the_contents_pages(blocks, contents_entries):
    numbered = [e for e in contents_entries if e != "Exercises"]
    # The appendix title heads no text of its own: A.1 starts straight after it.
    numbered.remove("A Practical Guide and Further Reading")
    found = []
    for b in blocks:
        name = b["section"]
        if re.match(r"(\d+|A)(\.\d+)? ", name) and name not in found:
            found.append(name)
    assert sorted(found) == sorted(numbered)


def test_only_front_matter_and_exercises_are_outside_the_contents(blocks, contents_entries):
    others = {b["section"] for b in blocks} - set(contents_entries)
    exercises = {f"Chapter {n} Exercises" for n in range(1, 10)}
    assert contents_entries.count("Exercises") == len(exercises)
    assert others == {"Title page", "Preface"} | exercises


# ---------------------------------------------------------------- tables

def test_tables_are_rectangular_with_no_broken_words(blocks):
    for b in of_type(blocks, "table"):
        assert b["rows"], b["label"]
        for row in b["rows"]:
            assert len(row) == len(b["header"]), (b["label"], row)
            assert all(cell for cell in row), (b["label"], row)  # no cell lost to a neighbour
            assert not any(cell.endswith("-") for cell in row), (b["label"], row)


def test_wrapped_cells_are_merged(blocks):
    a11 = table(blocks, "A.1.1")
    assert len(a11["rows"]) == 8
    assert a11["header"][1] == "Interpretability"
    assert a11["rows"][0][0] == "Linear / logistic regression"
    t131 = table(blocks, "1.3.1")
    assert ["Reinforcement", "Rewards from actions", "Maximise long-term reward",
            "Q-learning, policy-gradient methods"] in t131["rows"]


def test_numeric_table_keeps_columns(blocks):
    t = table(blocks, "1.2.1")
    assert t["header"] == ["House", "Area (m^2)", "Bedrooms", "Age (years)",
                           "Distance to centre (km)", "Price ($1000)"]
    assert t["rows"][3] == ["4", "150", "4", "10", "14.2", "360"]


def test_confusion_matrix_spanning_labels(blocks):
    t = table(blocks, "5.3.1")
    assert t["header"] == ["", "Predicted Positive", "Predicted Negative"]
    assert t["rows"] == [["Actual Positive", "True positive (TP)", "False negative (FN)"],
                         ["Actual Negative", "False positive (FP)", "True negative (TN)"]]


# ---------------------------------------------------------------- figures

def test_figure_crops_exist_and_are_not_empty(blocks):
    for b in of_type(blocks, "figure"):
        path = Path(b["image"])
        assert path.is_file(), b["label"]
        pix = pymupdf.Pixmap(str(path))
        assert pix.width > 300 and pix.height > 150, (b["label"], pix.width, pix.height)


def test_figure_keeps_its_words(blocks):
    tree = next(b for b in blocks if b["label"] == "Figure 7.1.1")
    words = " ".join(tree["figure_text"])
    for w in ["Income above 40k?", "Has guarantor?", "Debt ratio above 0.45?", "Approve", "Reject"]:
        assert w in words


# ---------------------------------------------------------------- formulas, definitions, examples

def test_numbered_formulas_rebuilt(blocks):
    formulas = {b["label"]: b for b in of_type(blocks, "formula")}
    assert set(formulas) == {"Equation 2.2.1", "Equation 2.3.1", "Equation 3.1.1", "Equation 4.1.1"}
    assert formulas["Equation 4.1.1"]["text"] == "sigmoid(z) = 1 / (1 + e^(−z))."
    bayes = formulas["Equation 2.2.1"]
    assert " / P(evidence)" in bayes["text"]
    box = next(b for b in blocks if b["id"] == bayes["inside"])
    assert box["kind"] == "definition" and bayes["text"] in box["text"]


def test_every_definition_box_is_one_whole_block(blocks, raw_text):
    in_pdf = re.findall(r"Definition ([A-Z0-9]+\.\d+\.\d+) \(", raw_text)
    defs = [b for b in blocks if b["kind"] == "definition"]
    assert [re.match(r"Definition (\S+) ", b["text"]).group(1) for b in defs] == in_pdf
    cross_page = next(b for b in defs if b["title"].startswith("Definition 7.2.1"))
    assert cross_page["pages"] == [34, 35] and cross_page["text"].endswith("tabular data.")


def test_every_worked_example_is_one_whole_block(blocks, raw_text):
    examples = [b for b in blocks if b["kind"] == "worked_example"]
    assert len(examples) == raw_text.count("Worked Example:")
    for b in examples:
        assert b["text"].startswith("Worked Example:")
    others = [b for b in blocks if b["kind"] != "worked_example" and "Worked Example:" in b["text"]]
    assert not others


def test_paragraph_continues_across_page_break(blocks):
    para = next(b for b in blocks if "hiding a word in a sentence" in b["text"])
    assert para["pages"] == [6, 7]
    assert "human labelling." in para["text"]


# ---------------------------------------------------------------- exercises

def test_exercises_are_tagged_per_chapter(blocks):
    ex = [b for b in blocks if b["kind"] == "exercises"]
    assert [b["section"] for b in ex] == [f"Chapter {n} Exercises" for n in range(1, 10)]
    for b in blocks:
        if b["kind"] != "exercises":
            assert not re.match(r"^\d\.\d (Why|Explain|Describe|Give|Write|Name)", b["text"]), b["id"]


# ---------------------------------------------------------------- errors

def test_missing_pdf_gives_error_not_crash(tmp_path):
    assert main(["--pdf", str(tmp_path / "missing.pdf"), "--out", str(tmp_path / "x.json")]) == 1


def test_unreadable_pdf_gives_error_not_crash(tmp_path):
    bad = tmp_path / "bad.pdf"
    bad.write_bytes(b"this is not a pdf")
    assert main(["--pdf", str(bad), "--out", str(tmp_path / "x.json"),
                 "--figures", str(tmp_path / "f"), "--review", str(tmp_path / "r.md")]) == 1
