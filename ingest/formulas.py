"""Rebuild numbered display formulas into one line of plain text.

A display formula is recognised by its equation number, e.g. "(4.1.1)", at
the right margin. Everything within ``BAND`` points above or below that
number belongs to the formula. If a short horizontal rule lies in that band,
it is a fraction bar: words above it are the numerator, words below the
denominator, words to its left and right stay outside.

    sigmoid(z) =    1         becomes    sigmoid(z) = 1 / (1 + e^(−z)).
                 -------
                 1 + e^−z
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import pymupdf

from ingest.layout import Line, PageData, Word
from ingest.text_utils import tidy

EQ_NUMBER = re.compile(r"^\(((?:\d+|[A-Z])\.\d+\.\d+)\)$")
BAND = 11.0  # half-height of a display formula, in points (a body line is ~12.6 apart)


@dataclass
class Formula:
    number: str  # "4.1.1"
    text: str  # "sigmoid(z) = 1 / (1 + e^(−z))."
    bbox: pymupdf.Rect
    lines: list[Line]  # lines used, so the caller can mark them as consumed


def _join(words: list[Word]) -> str:
    return tidy(" ".join(w.text for w in sorted(words, key=lambda w: w.x0)))


def _wrap(s: str) -> str:
    return s if " " not in s else f"({s})"


def find_formulas(pd: PageData, free: list[Line]) -> list[Formula]:
    found = []
    for line in free:
        if line.rotated or line.is_formula:
            continue
        num_word = line.words[-1]
        m = EQ_NUMBER.match(num_word.text)
        if not m or num_word.x0 < pd.width * 0.7:
            continue
        cy = num_word.cy
        band = [l for l in free if not l.rotated and abs(l.cy - cy) <= BAND]
        words = [w for l in band for w in l.words if w is not num_word]
        if not words:
            continue
        x0, x1 = min(w.x0 for w in words), max(w.x1 for w in words)
        bars = [r for r, width in pd.hrules
                if width < 0.6 and abs(r.y0 - cy) <= BAND and r.x0 >= x0 - 2 and r.x1 <= x1 + 2]
        if bars:
            bar = bars[0]
            left = [w for w in words if w.cx < bar.x0]
            right = [w for w in words if w.cx > bar.x1]
            middle = [w for w in words if bar.x0 <= w.cx <= bar.x1]
            num = [w for w in middle if w.cy < bar.y0]
            den = [w for w in middle if w.cy > bar.y0]
            parts = [_join(left), f"{_wrap(_join(num))} / {_wrap(_join(den))}", _join(right)]
            text = tidy(" ".join(p for p in parts if p))
        else:
            text = _join(words)
        bbox = pymupdf.Rect(x0, min(w.y0 for w in words), num_word.x1, max(w.y1 for w in words))
        found.append(Formula(m.group(1), text, bbox, band))
    return found


def as_line(f: Formula, page: int) -> Line:
    """A stand-in line holding the rebuilt formula, so it can sit inside a box or paragraph."""
    word = Word(f.bbox.x0, f.bbox.y0, f.bbox.x1, f.bbox.y1, f"{f.text} ({f.number})", 10.0, False)
    return Line(page, [word], baseline=f.bbox.y1, is_formula=True)
