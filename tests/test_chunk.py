"""Stage 3 checks for chunking.

The first half uses made-up blocks. The second half chunks the real book
(skipped if the PDF is not in data/).
"""

import re

import pymupdf
import pytest

from ingest.chunk import (DEFAULT_DESCRIPTIONS, MAX_TOKENS, build_chunks, load_descriptions,
                          search_pieces, table_lines, token_counter)
from ingest.extract import DEFAULT_PDF, extract


def block(id_, kind="paragraph", type_="text", text="some text", section="1.1 A", page=1,
          title="", label="", **extra):
    return {"id": id_, "type": type_, "kind": kind, "section": section, "page": page,
            "pages": [page], "label": label, "title": title, "text": text, **extra}


# ---------------------------------------------------------------- made-up blocks

def test_table_rows_use_the_first_column_as_the_name():
    lines = table_lines(["Animal", "Legs", "Flies"], [["Dog", "4", "no"], ["Bird", "2", "yes"]])
    assert lines == ["Row names: Animal", "Dog: Legs = 4 | Flies = no", "Bird: Legs = 2 | Flies = yes"]


def test_table_with_a_blank_corner_has_no_row_names_line():
    assert table_lines(["", "Dog"], [["Legs", "4"]]) == ["Legs: Dog = 4"]


@pytest.mark.parametrize("first_column", [["1", "2"], ["Low", "Low"]])
def test_table_rows_name_every_column_when_the_first_is_not_a_name(first_column):
    lines = table_lines(["Size", "Cost"], [[first_column[0], "5"], [first_column[1], "6"]])
    assert lines == [f"Size = {first_column[0]} | Cost = 5", f"Size = {first_column[1]} | Cost = 6"]


def test_untitled_paragraph_joins_only_within_its_section():
    chunks = build_chunks([block("b1", title="Term", text="Term. Meaning."),
                           block("b2", text="More about it."),
                           block("b3", section="1.2 B", text="A new topic.")], {})
    assert [c["block_ids"] for c in chunks] == [["b1", "b2"], ["b3"]]
    assert chunks[0]["text"] == "Term. Meaning.\nMore about it."


def test_formula_chunk_takes_the_page_of_the_formula():
    chunks = build_chunks([
        block("b1", title="Term", text="Term. The rule is:", page=4),
        block("b2", "equation", "formula", text="y = x.", page=5, label="Equation 1.1.1", inside=None),
        block("b3", text="It applies widely.", page=5)], {})
    assert len(chunks) == 1
    c = chunks[0]
    assert (c["type"], c["page"], c["pages"], c["label"]) == ("formula", 5, [4, 5], "Equation 1.1.1")
    assert c["text"] == "Term. The rule is:\ny = x.  (Equation 1.1.1)\nIt applies widely."


def test_formula_inside_a_box_is_numbered_once_not_repeated():
    chunks = build_chunks([
        block("b1", "definition", text="Definition. We have y = x. (1.1.1) Always."),
        block("b2", "equation", "formula", text="y = x.", label="Equation 1.1.1", inside="b1")], {})
    assert [c["text"] for c in chunks] == ["Definition. We have y = x.  (Equation 1.1.1) Always."]
    assert chunks[0]["type"] == "formula" and chunks[0]["block_ids"] == ["b1", "b2"]


def test_long_figure_is_split_between_lines_with_the_caption_repeated():
    lines = [f"line {i} " + "word " * 5 for i in range(6)]
    chunk = {"id": "c1", "type": "figure", "section": "1.1 A",
             "text": "\n".join(["Figure 1.1.1. Caption."] + lines)}
    count = lambda s: len(s.split())
    pieces = search_pieces(chunk, count, limit=30)
    assert len(pieces) > 1
    for p in pieces:
        assert p.startswith("1.1 A\nFigure 1.1.1. Caption.\n") and count(p) <= 30
    assert [l for p in pieces for l in p.split("\n")[2:]] == lines  # nothing lost or repeated


# ---------------------------------------------------------------- the real book

@pytest.fixture(scope="module")
def book(tmp_path_factory):
    if not DEFAULT_PDF.is_file():
        pytest.skip("book PDF not in data/")
    out = tmp_path_factory.mktemp("chunk")
    blocks = extract(DEFAULT_PDF, out / "book.json", out / "figures", None)
    descriptions = load_descriptions(DEFAULT_DESCRIPTIONS)
    return blocks, descriptions, build_chunks(blocks, descriptions)


@pytest.fixture(scope="module")
def count():
    return token_counter()


def test_every_block_is_in_exactly_one_chunk(book):
    # Nothing is excluded here: the Contents pages and running headers never become blocks.
    blocks, _, chunks = book
    used = [i for c in chunks for i in c["block_ids"]]
    assert sorted(used) == sorted(b["id"] for b in blocks)


def test_no_text_is_lost(book):
    blocks, descriptions, chunks = book
    chunk_of = {i: c for c in chunks for i in c["block_ids"]}
    for b in blocks:
        chunk = chunk_of[b["id"]]
        label = chunk["label"]
        text = chunk["text"].replace(f"  ({label})", "")
        if b["type"] == "table":
            for cell in [b["caption"], *b["header"], *(c for row in b["rows"] for c in row)]:
                assert cell in text, (b["label"], cell)
        elif b["type"] == "figure":
            assert b["caption"] in text and descriptions[b["label"]] in text, b["label"]
        else:
            printed = f" ({label.split()[-1]})" if chunk["type"] == "formula" else ""
            assert b["text"].replace(printed, "") in text, b["id"]  # only the number is rewritten


def test_15_table_chunks_and_18_figure_chunks(book):
    _, _, chunks = book
    for type_, expected in (("table", 15), ("figure", 18)):
        labels = [c["label"] for c in chunks if c["type"] == type_]
        assert len(labels) == len(set(labels)) == expected


def test_four_formula_chunks_and_worked_examples_stay_alone(book):
    blocks, _, chunks = book
    assert sum(c["type"] == "formula" for c in chunks) == 4
    examples = [c for c in chunks if c["kind"] == "worked_example"]
    assert len(examples) == sum(b["kind"] == "worked_example" for b in blocks)
    assert all(len(c["block_ids"]) == 1 for c in examples)


def test_stacked_fractions_and_the_exponent_come_through(book):
    # Compared by eye with the page images: PDF pages 11 and 20.
    _, _, chunks = book
    text = {c["label"]: c["text"] for c in chunks if c["type"] == "formula"}
    bayes = "P(hypothesis | evidence) = (P(evidence | hypothesis) × P(hypothesis)) / P(evidence)."
    sigmoid = "sigmoid(z) = 1 / (1 + e^(−z))."  # the minus is U+2212, as printed
    assert f"{bayes}  (Equation 2.2.1)" in text["Equation 2.2.1"]
    assert f"{sigmoid}  (Equation 4.1.1)" in text["Equation 4.1.1"]


def test_each_formula_is_numbered_exactly_once(book):
    _, _, chunks = book
    for c in chunks:
        if c["type"] == "formula":
            assert c["text"].count(c["label"].split()[1] + ")") == 1, c["label"]


def test_chapter_summaries_are_filed_under_the_chapter(book):
    _, _, chunks = book
    summaries = [c for c in chunks if c["kind"] == "summary"]
    assert [c["section"].split()[0] for c in summaries] == [str(n) for n in range(1, 10)]


def test_contents_pages_are_not_in_any_chunk(book):
    _, _, chunks = book
    assert not any({3, 4} & set(c["pages"]) or c["section"] == "Contents" for c in chunks)


def _letters(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def test_page_is_where_the_chunk_starts_or_where_its_formula_is(book):
    _, _, chunks = book
    with pymupdf.open(DEFAULT_PDF) as doc:
        pages = {n: doc[n - 1].get_text() for n in range(1, len(doc) + 1)}
    for c in chunks:
        assert c["page"] in c["pages"]
        if c["type"] == "formula":
            number = c["label"].split()[1]
            assert f"({number})" in pages[c["page"]], c["id"]
        else:
            assert c["page"] == min(c["pages"]), c["id"]
            assert _letters(c["text"])[:20] in _letters(pages[c["page"]]), (c["id"], c["page"])


def test_every_search_piece_fits_the_embedding_model(book, count):
    _, _, chunks = book
    for c in chunks:
        pieces = search_pieces(c, count)
        first_line = c["text"].split("\n")[0]
        for p in pieces:
            assert count(p) <= MAX_TOKENS, (c["id"], count(p))
            assert p.startswith(c["section"] + "\n")
            if c["type"] in ("table", "figure"):
                assert p.startswith(f"{c['section']}\n{first_line}\n"), c["label"]
        everything = "\n".join(pieces)
        assert all(line in everything for line in c["text"].split("\n")), c["id"]
