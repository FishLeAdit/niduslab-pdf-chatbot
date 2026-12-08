"""Unit tests for line joining and line-end hyphens (no PDF needed)."""

from ingest.text_utils import merge_hyphen


def test_compound_number_keeps_hyphen_even_if_unseen():
    assert merge_hyphen("seventy-", "five", set()) == "seventy-five"
    assert merge_hyphen("Twenty-", "one,", set()) == "Twenty-one,"


def test_broken_word_is_joined_when_book_knows_it():
    assert merge_hyphen("re-", "gression", {"regression"}) == "regression"


def test_real_compound_keeps_hyphen():
    assert merge_hyphen("long-", "term", {"long", "term"}) == "long-term"
