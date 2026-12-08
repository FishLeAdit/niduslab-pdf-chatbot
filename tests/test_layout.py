"""Word splitting when the PDF leaves a gap instead of writing a space.

Uses made-up lines, so it does not need the book.
"""

from ingest.layout import _words_from_raw_line


def raw_line(letters: str, size: float, gap_after: int, gap: float) -> dict:
    """A line of touching letters with one gap (as a fraction of size) after letter `gap_after`."""
    chars, x = [], 0.0
    for i, c in enumerate(letters):
        chars.append({"c": c, "bbox": (x, 0.0, x + size * 0.5, size)})
        x += size * 0.5 + (size * gap if i == gap_after else 0.0)
    span = {"chars": chars, "size": size, "font": "Test-Bold", "flags": 16, "origin": (0.0, size)}
    return {"spans": [span]}


def words(line: dict) -> list[str]:
    return [w.text for w in _words_from_raw_line(line)[0]]


def test_tight_gap_in_a_large_title_is_a_space():
    assert words(raw_line("BigTitle", 34.0, gap_after=2, gap=0.098)) == ["Big", "Title"]


def test_letters_that_touch_in_a_large_title_stay_one_word():
    assert words(raw_line("Title", 34.0, gap_after=2, gap=0.03)) == ["Title"]


def test_same_small_gap_in_body_text_is_not_a_space():
    # Body text has gaps like this before quote marks and apostrophes.
    assert words(raw_line("filter's", 10.0, gap_after=5, gap=0.098)) == ["filter's"]


def test_wide_gap_in_body_text_is_a_space():
    assert words(raw_line("xandy", 10.0, gap_after=0, gap=0.25)) == ["x", "andy"]
