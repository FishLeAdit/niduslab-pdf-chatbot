"""Rebuild tables from word positions.

The book's tables have no vertical lines; they use three horizontal rules
(top, under the header, bottom). pdfplumber's default table finder needs
cell borders, so it fails here. Instead we:

1. Find the table area: from the caption (which sits above the table) to the
   bottom rule. One table (the confusion matrix) has no top/bottom rules; for
   it we take the compact block of short lines under the caption.
2. Find the columns: project every body word onto the x-axis. Where no word
   covers a stretch at least ``COLUMN_GAP`` wide, there is a column break.
3. Find the rows: a line that has text in every column starts a new row; a
   line with some columns empty is a wrapped continuation of the row above.
4. Header words that straddle two columns (like "Predicted" over
   "Positive | Negative") and rotated labels (like "Actual") are spanning
   labels; they are prefixed to the cells they cover.
"""

from __future__ import annotations

from dataclasses import dataclass

import pymupdf

from ingest.layout import Line, PageData, Word
from ingest.text_utils import join_two, tidy

COLUMN_GAP = 8.0  # LaTeX puts 12pt between columns; justified words inside a cell are covered by other rows
TOPRULE_SEARCH = 25.0  # the top rule sits just below the caption
HEAVY_RULE = 0.7  # booktabs top/bottom rules are ~0.8pt thick, the middle rule ~0.5pt


@dataclass
class TableResult:
    header: list[str]
    rows: list[list[str]]
    bbox: pymupdf.Rect
    lines: list[Line]  # the lines used, so the caller can mark them as consumed


def _region_with_rules(pd: PageData, caption_bottom: float):
    """Return (top, header_split, bottom) using booktabs rules, or None."""
    below = sorted((r for r in pd.hrules if r[0].y0 > caption_bottom), key=lambda r: r[0].y0)
    if not below or below[0][0].y0 - caption_bottom > TOPRULE_SEARCH:
        return None
    top_rect, top_w = below[0]
    same_width = [r for r in below[1:] if abs(r[0].x0 - top_rect.x0) < 3 and abs(r[0].x1 - top_rect.x1) < 3]
    heavy = [r for r in same_width if r[1] >= HEAVY_RULE]
    if not heavy:
        return None
    bottom = heavy[0][0].y0
    middles = [r for r in same_width if r[0].y0 < bottom]
    split = middles[0][0].y0 if middles else None
    return top_rect.y0, split, bottom, top_rect.x0, top_rect.x1


def _region_without_rules(pd: PageData, caption_bottom: float, free: list[Line]):
    """Compact block of short lines directly under the caption (tables drawn without top/bottom rules)."""
    text_width = pd.text_right - min((l.x0 for l in pd.lines), default=50)
    bottom = caption_bottom
    for line in sorted((l for l in free if l.y0 >= caption_bottom - 1), key=lambda l: l.y0):
        if line.y0 - bottom > 16 or (line.x1 - line.x0) > 0.75 * text_width:
            break
        bottom = max(bottom, line.y1)
    if bottom == caption_bottom:
        return None
    inside = [r for r in pd.hrules if caption_bottom < r[0].y0 < bottom]
    split = min((r[0].y0 for r in inside), default=None)
    return caption_bottom, split, bottom + 0.5, 0.0, pd.width


def _columns(words: list[Word], vrules: list[pymupdf.Rect]) -> list[tuple[float, float]]:
    spans = sorted((w.x0, w.x1) for w in words)
    cols: list[list[float]] = []
    for x0, x1 in spans:
        if cols and x0 - cols[-1][1] < COLUMN_GAP and not any(cols[-1][1] <= v.x0 <= x0 for v in vrules):
            cols[-1][1] = max(cols[-1][1], x1)
        else:
            cols.append([x0, x1])
    return [(a, b) for a, b in cols]


def _overlaps(word: Word, cols: list[tuple[float, float]]) -> list[int]:
    return [i for i, (a, b) in enumerate(cols) if min(word.x1, b) - max(word.x0, a) > 2.0]


def _column_of(word: Word, cols: list[tuple[float, float]]) -> int:
    hits = _overlaps(word, cols)
    if hits:
        return max(hits, key=lambda i: min(word.x1, cols[i][1]) - max(word.x0, cols[i][0]))
    return min(range(len(cols)), key=lambda i: abs(word.cx - (cols[i][0] + cols[i][1]) / 2))


def extract_table(pd: PageData, caption_bottom: float, free: list[Line], vocab: set[str]) -> TableResult | None:
    region = _region_with_rules(pd, caption_bottom) or _region_without_rules(pd, caption_bottom, free)
    if region is None:
        return None
    top, split, bottom, rx0, rx1 = region
    in_table = [l for l in free if top - 1 <= l.cy <= bottom + 1 and l.x1 >= rx0 - 30 and l.x0 <= rx1 + 30]
    if split is None:  # no rule under the header: the first line is the header
        first = min((l.y1 for l in in_table if not l.rotated), default=top)
        split = first + 0.5

    flat = [l for l in in_table if not l.rotated]
    rotated = [l for l in in_table if l.rotated]
    header_lines = [l for l in flat if l.cy < split]
    body_lines = [l for l in flat if l.cy > split]

    cols = _columns([w for l in body_lines for w in l.words], pd.vrules)
    n = len(cols)

    # Header: one cell per column, built from all header lines; straddling words are spanning labels.
    header = [""] * n
    spanning: list[tuple[str, list[int]]] = []
    for line in header_lines:
        span_words: list[Word] = []
        for w in line.words:
            if len(_overlaps(w, cols)) >= 2:
                span_words.append(w)
            else:
                c = _column_of(w, cols)
                header[c] = join_two(header[c], w.text, vocab)
        if span_words:
            covered = sorted({c for w in span_words for c in _overlaps(w, cols)})
            spanning.append((" ".join(w.text for w in span_words), covered))
    for label, covered in spanning:
        for c in covered:
            header[c] = f"{label} {header[c]}".strip()

    # Body: a line with every column filled starts a new row; otherwise it continues the row above.
    rows: list[list[str]] = []
    row_spans: list[list[float]] = []  # vertical extent of each row, for rotated labels
    for line in body_lines:
        cells = [""] * n
        for w in line.words:
            c = _column_of(w, cols)
            cells[c] = f"{cells[c]} {w.text}".strip()
        if not rows or all(cells):
            rows.append(cells)
            row_spans.append([line.y0, line.y1])
        else:
            rows[-1] = [join_two(old, new, vocab) for old, new in zip(rows[-1], cells)]
            row_spans[-1][1] = line.y1

    # Rotated labels (e.g. "Actual" running down the side) are prefixed to the rows they cover.
    for r in rotated:
        label = r.text
        for i, (y0, y1) in enumerate(row_spans):
            if min(y1, r.y1) - max(y0, r.y0) > 2:
                rows[i][0] = f"{label} {rows[i][0]}".strip()

    header = [tidy(h) for h in header]
    rows = [[tidy(c) for c in row] for row in rows]
    x0 = min(l.x0 for l in in_table)
    x1 = max(l.x1 for l in in_table)
    return TableResult(header, rows, pymupdf.Rect(x0, top, x1, bottom), in_table)


def to_markdown(header: list[str], rows: list[list[str]]) -> str:
    def esc(s: str) -> str:
        return s.replace("|", "\\|")

    lines = ["| " + " | ".join(esc(h) for h in header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(esc(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)
