"""Keyword search, merging the two rankings, and fetching by number.

Made-up texts and a fake embedding function, except the last test, which reads
data/chunks.json (skipped if it has not been built).
"""

import json

import pytest

from app.bm25 import BM25, tokenize
from app.retrieval import (DEFAULT_CHUNKS, Retriever, load_chunks, merge_rankings, named_chunks)
from ingest.index import build_index
from tests.test_retrieval import fake_embed


# ---------------------------------------------------------------- tokeniser

def test_single_letters_and_digits_are_kept():
    assert tokenize("C, k and F1; x = 2") == ["c", "k", "and", "f1", "x", "2"]
    assert tokenize("Table 3.1.1 at 0.5, k-NN") == ["table", "3.1.1", "at", "0.5", "k", "nn"]


def test_accents_are_ignored():
    assert tokenize("Naïve Bayes") == tokenize("naive bayes") == ["naive", "bayes"]


@pytest.mark.parametrize("american, british", [
    ("regularization", "regularisation"), ("neighbor", "neighbour"), ("neighbors", "neighbours"),
    ("neighborhood", "neighbourhood"), ("optimize", "optimise"), ("optimizers", "optimisers"),
    ("generalized", "generalised"), ("analyze", "analyse"), ("behavior", "behaviour"),
    ("color", "colour"), ("modeling", "modelling"), ("labeled", "labelled"),
    ("center", "centre"), ("centered", "centred"), ("millimeters", "millimetres"), ("gray", "grey")])
def test_american_and_british_spellings_match(american, british):
    assert tokenize(american) == tokenize(british)


def test_short_words_that_only_look_british_are_left_alone():
    words = "four hour your noise rise raise tell analysis size"
    assert tokenize(words) == words.split()


@pytest.mark.parametrize("words", [
    "y ŷ", "for four fore", "or our", "hour hr", "rise rize", "prise prize", "tell tel",
    "filed filled", "contour contort", "motor meter mentor"])
def test_different_words_stay_different(words):
    tokens = [tokenize(word) for word in words.split()]
    assert len({tuple(t) for t in tokens}) == len(tokens), tokens


def test_a_symbol_keeps_its_accent_however_it_is_encoded():
    assert tokenize("ŷ") == tokenize("ŷ") == ["ŷ"]  # one character, or letter + mark


# ---------------------------------------------------------------- BM25 and merging

def test_bm25_prefers_the_rare_word_and_scores_zero_without_overlap():
    scores = BM25(["the cat sat", "the dog sat", "the setting C", "unrelated text"]).scores("the C")
    assert scores.index(max(scores)) == 2
    assert scores[3] == 0.0


def test_merging_by_position():
    # "b" is second and first; it beats "a" (first and third) and "c" (only in one list).
    assert merge_rankings(["a", "b", "c"], ["b", "d", "a"])[:2] == ["b", "a"]
    assert merge_rankings(["a", "b"], []) == ["a", "b"]


# ---------------------------------------------------------------- names

def chunk(id_, text, *more, kind="paragraph", label=""):
    return {"id": id_, "kind": kind, "label": label, "text": text, "pieces": [text, *more]}


CHUNKS = [
    chunk("c1", "regularisation zebra", "zebra again", kind="figure", label="Figure 1.2.3"),
    chunk("c2", "sizes of things", kind="table", label="Table A.1.1"),
    chunk("c3", "a rule", label="Equation 4.1.1", kind="paragraph"),
    chunk("c4", "3.1 Count the zebra.\n3.2 Name a neighbour.", kind="exercises"),
    chunk("c5", "4.1 Draw something.", kind="exercises"),
    chunk("c6", "represent this sentence for searching relevant passages"),
]


@pytest.mark.parametrize("question, expected", [
    ("What does Table A.1.1 say?", ["c2"]),
    ("explain fig. 1.2.3", ["c1"]),
    ("Use equation (4.1.1) please", ["c3"]),
    ("What does exercise 3.2 ask?", ["c4"]),
    ("Compare exercises 3.1 and 4.1", ["c4", "c5"]),
    ("Figure 1.2.3 and table a.1.1", ["c1", "c2"]),
    ("What is in Table 9.9.9?", []),
    ("What does exercise 3.9 ask?", []),
    ("Is 1.2.3 a good version number for a table?", []),
])
def test_chunks_named_by_number(question, expected):
    assert named_chunks(question, CHUNKS) == expected


@pytest.fixture
def retriever(tmp_path):
    build_index(CHUNKS, tmp_path / "chroma", fake_embed)
    path = tmp_path / "chunks.json"
    path.write_text(json.dumps({"chunks": CHUNKS}), encoding="utf-8")
    return Retriever(path, tmp_path / "chroma", embed=fake_embed)


def test_named_chunk_comes_first_once_and_the_rest_fill_up(retriever):
    found = [c["id"] for c in retriever.search("zebra in table A.1.1", k=3)]
    assert found[0] == "c2" and len(found) == len(set(found)) == 3


def test_keyword_search_follows_the_exercise_rule(retriever):
    assert [i for i, _ in retriever.keyword_ranking("zebra")] == ["c1"]
    assert {i for i, _ in retriever.keyword_ranking("zebra exercise")} == {"c1", "c4"}


def test_keyword_search_counts_a_two_piece_chunk_once(retriever):
    assert [i for i, _ in retriever.keyword_ranking("zebra")].count("c1") == 1


def test_keyword_search_does_not_see_the_query_prefix(retriever):
    assert retriever.prefix  # the default prefix is set
    assert retriever.keyword_ranking("quokka") == []


def test_keyword_search_matches_american_spelling(retriever):
    assert [i for i, _ in retriever.keyword_ranking("regularization")] == ["c1"]


def test_every_labelled_chunk_and_exercise_in_the_book_can_be_named():
    if not DEFAULT_CHUNKS.is_file():
        pytest.skip("run python -m ingest.chunk first")
    chunks = load_chunks()
    labelled = [c for c in chunks if c["label"]]
    assert len(labelled) == 15 + 18 + 4
    for c in labelled:
        assert named_chunks(f"Tell me about {c['label']}", chunks) == [c["id"]], c["label"]
    exercise_sets = [c for c in chunks if c["kind"] == "exercises"]
    for c in exercise_sets:
        chapter = c["section"].split()[1]
        numbers = [line.split()[0] for line in c["text"].split("\n")]
        assert numbers == [f"{chapter}.{n}" for n in range(1, len(numbers) + 1)], c["section"]
        for number in numbers:
            assert named_chunks(f"What is exercise {number}?", chunks) == [c["id"]], number
