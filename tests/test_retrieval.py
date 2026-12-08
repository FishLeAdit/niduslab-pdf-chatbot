"""Stage 3 checks for the index and search.

A fake embedding function (word counts) stands in for the model, so these
check the plumbing, not search quality. Search quality is measured by
``python -m tests.retrieval_check``.
"""

import hashlib
import json
import math

import pytest

from app.retrieval import (QUERY_PREFIX, IndexNotReady, Retriever, best_per_chunk,
                           embedding_function)
from ingest.chunk import MAX_TOKENS
from ingest.index import build_index


def fake_embed(texts):
    vectors = []
    for text in texts:
        v = [0.0] * 64
        for word in text.lower().split():
            v[int(hashlib.md5(word.encode()).hexdigest(), 16) % 64] += 1.0
        length = math.sqrt(sum(x * x for x in v)) or 1.0
        vectors.append([x / length for x in v])
    return vectors


def chunk(id_, *pieces, kind="paragraph"):
    return {"id": id_, "kind": kind, "label": "", "text": " ".join(pieces), "pieces": list(pieces)}


CHUNKS = [chunk("c1", "apples apples apples", "apples apples pears", kind="figure"),
          chunk("c2", "apples bananas"),
          chunk("c3", "trains and rails"),
          chunk("c4", "apples apples apples apples", kind="exercises")]


def save(tmp_path, chunks):
    path = tmp_path / "chunks.json"
    path.write_text(json.dumps({"chunks": chunks}), encoding="utf-8")
    return path


@pytest.fixture
def retriever(tmp_path):
    build_index(CHUNKS, tmp_path / "chroma", fake_embed)
    return Retriever(save(tmp_path, CHUNKS), tmp_path / "chroma", embed=fake_embed, prefix="")


def test_best_per_chunk_keeps_the_best_score_once():
    assert best_per_chunk([("a", 0.5), ("b", 0.7), ("a", 0.9)]) == [("a", 0.9), ("b", 0.7)]


def test_a_two_piece_chunk_appears_once_and_does_not_take_two_places(retriever):
    found = retriever.search("apples", k=2)
    assert [c["id"] for c in found] == ["c1", "c2"]  # not c1 twice
    assert found[0]["similarity"] == pytest.approx(1.0, abs=1e-5)  # its better piece


def test_exercises_are_searched_only_when_asked_for(retriever):
    assert "c4" not in [c["id"] for c in retriever.search("apples", k=4)]
    assert "c4" in [c["id"] for c in retriever.search("apples exercise", k=4)]


def test_prefix_goes_on_questions_only(tmp_path):
    seen = []

    def spy(texts):
        seen.append(list(texts))
        return fake_embed(texts)

    build_index(CHUNKS, tmp_path / "chroma", spy)
    Retriever(save(tmp_path, CHUNKS), tmp_path / "chroma", embed=spy).search("apples")
    indexed, asked = seen
    assert not any(QUERY_PREFIX in text for text in indexed)
    assert asked == [QUERY_PREFIX + "apples"]


def test_empty_question_is_rejected(retriever):
    with pytest.raises(ValueError):
        retriever.search("   ")


def test_missing_or_out_of_date_index_gives_a_clear_error(tmp_path):
    path = save(tmp_path, CHUNKS)
    with pytest.raises(IndexNotReady, match="ingest.index"):
        Retriever(path, tmp_path / "nothing", embed=fake_embed)
    build_index(CHUNKS, tmp_path / "chroma", fake_embed)
    save(tmp_path, CHUNKS[:2])  # chunks rebuilt, index not
    with pytest.raises(IndexNotReady, match="does not match"):
        Retriever(path, tmp_path / "chroma", embed=fake_embed)


def test_unreadable_chunk_file_gives_a_clear_error(tmp_path):
    bad = tmp_path / "chunks.json"
    bad.write_text("not json", encoding="utf-8")
    with pytest.raises(IndexNotReady, match="ingest.chunk"):
        Retriever(bad, tmp_path, embed=fake_embed)


def test_the_real_model_reads_as_many_tokens_as_the_chunker_assumes():
    long_text = "word " * 600
    embed = embedding_function()
    # Text beyond the limit is ignored: changing it must not change the vector,
    # while changing a word just inside the limit must.
    inside = "word " * (MAX_TOKENS - 10) + "zebra"
    assert embed([long_text])[0] == pytest.approx(embed([long_text + " zebra"])[0], abs=1e-6)
    assert embed([inside])[0] != pytest.approx(embed(["word " * (MAX_TOKENS - 9)])[0], abs=1e-6)


def book_chunk(id_, text, kind, section, type_="text"):
    return {"id": id_, "kind": kind, "label": "", "text": text, "pieces": [text],
            "section": section, "type": type_}


SECTION_BOOK = [book_chunk("f1", "rule for updating beliefs", "definition", "2.2", "formula"),
                book_chunk("w1", "apples test example", "worked_example", "2.2"),
                book_chunk("f2", "another rule", "definition", "3.1", "formula"),
                book_chunk("p1", "apples paragraph", "paragraph", "3.1")]


@pytest.fixture
def section_retriever(tmp_path):
    build_index(SECTION_BOOK, tmp_path / "chroma", fake_embed)
    return lambda **kw: Retriever(save(tmp_path, SECTION_BOOK), tmp_path / "chroma",
                                  embed=fake_embed, prefix="", **kw)


def test_a_worked_example_brings_its_sections_formula_after_the_k_best(section_retriever):
    found = section_retriever().search("apples", k=2)
    assert [c["id"] for c in found[:2]] in (["w1", "p1"], ["p1", "w1"])  # the k best, unchanged
    assert [c["id"] for c in found[2:]] == ["f1"]                          # 2.2's formula, not 3.1's
    assert found[2]["added"] and not found[0]["added"]


def test_no_section_formula_without_a_worked_example_or_when_turned_off(section_retriever):
    assert "f1" not in [c["id"] for c in section_retriever().search("apples paragraph", k=1)]
    found = section_retriever(use_section_formulas=False).search("apples", k=2)
    assert len(found) == 2


def test_a_formula_already_found_is_not_added_twice(section_retriever):
    ids = [c["id"] for c in section_retriever().search("apples rule updating beliefs", k=4)]
    assert ids.count("f1") == 1
