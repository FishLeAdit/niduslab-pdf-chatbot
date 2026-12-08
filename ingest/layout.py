"""Read one PDF page into simple geometric pieces.

PyMuPDF gives us characters with positions, fonts and sizes, plus the vector
drawings (lines and filled rectangles). This module turns that into:

- ``Word`` / ``Line``: text with its position, font size and boldness.
  Superscripts become ``^`` (``e^(−z)``, ``m^2``) so formulas stay readable.
- horizontal and vertical black rules (used by tables and fractions),
- coloured boxes (definitions, worked examples, Key Ideas, summaries).

Running headers and page numbers are dropped here, so nothing later sees them.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

import pymupdf

# Page geometry of this book (points; the page is 504 x 720).
HEADER_BOTTOM = 40.0  # running header and its rule sit above this line
FOOTER_TOP = 675.0  # the page number at the bottom sits below this line
BODY_SIZE_MIN = 9.5  # body text is ~10pt; figure labels and captions are 9pt or less

# LaTeX often leaves a gap instead of writing a space character. A gap wider than this
# fraction of the font size ends a word. Large titles are set tighter than body text
# (the cover's word gap is under 0.1), so they need their own, smaller limit.
WORD_GAP = 0.18
DISPLAY_SIZE_MIN = 20.0  # chapter titles and the cover
DISPLAY_WORD_GAP = 0.08


@dataclass
class Word:
    x0: float
    y0: float
    x1: float
    y1: float
    text: str
    size: float
    bold: bool

    @property
    def cx(self) -> float:
        return (self.x0 + self.x1) / 2

    @property
    def cy(self) -> float:
        return (self.y0 + self.y1) / 2


@dataclass
class Line:
    """One visual line of text: words that share a baseline, sorted left to right."""

    page: int  # 1-based PDF page
    words: list[Word]
    baseline: float
    rotated: bool = False
    is_formula: bool = False  # a display formula already rebuilt into one line of text

    @property
    def x0(self) -> float:
        return min(w.x0 for w in self.words)

    @property
    def x1(self) -> float:
        return max(w.x1 for w in self.words)

    @property
    def y0(self) -> float:
        return min(w.y0 for w in self.words)

    @property
    def y1(self) -> float:
        return max(w.y1 for w in self.words)

    @property
    def cy(self) -> float:
        return (self.y0 + self.y1) / 2

    @property
    def size(self) -> float:
        sizes = sorted(w.size for w in self.words)
        return sizes[len(sizes) // 2]

    @property
    def bold_start(self) -> bool:
        return self.words[0].bold

    @property
    def text(self) -> str:
        return " ".join(w.text for w in self.words)


@dataclass
class PageData:
    number: int  # 1-based
    width: float
    height: float
    lines: list[Line]
    hrules: list[tuple[pymupdf.Rect, float]]  # (rect, line thickness)
    vrules: list[pymupdf.Rect]
    boxes: list[pymupdf.Rect]
    drawings: list[pymupdf.Rect] = field(repr=False)
    text_right: float = 0.0  # right edge of full-width body lines on this page


def _is_bold(span: dict) -> bool:
    return "Bold" in span["font"] or bool(span["flags"] & 16)


def _span_role(span: dict, main_size: float, main_origin_y: float) -> str:
    """Return 'sup', 'sub' or 'normal' for a span, by its size and raised/lowered baseline."""
    if span["size"] < 0.85 * main_size:
        if span["origin"][1] < main_origin_y - 1.0:
            return "sup"
        if span["origin"][1] > main_origin_y + 1.0:
            return "sub"
    return "normal"


def _render_word(parts: list[tuple[str, str]]) -> str:
    """Join (role, char) pairs; mark superscripts with ^ and subscripts with _."""
    out, i = [], 0
    while i < len(parts):
        role = parts[i][0]
        j = i
        while j < len(parts) and parts[j][0] == role:
            j += 1
        chunk = "".join(c for _, c in parts[i:j])
        if role == "normal":
            out.append(chunk)
        else:
            mark = "^" if role == "sup" else "_"
            out.append(mark + (chunk if len(chunk) == 1 else f"({chunk})"))
        i = j
    return "".join(out)


def _words_from_raw_line(raw_line: dict) -> tuple[list[Word], float]:
    spans = [s for s in raw_line["spans"] if s["chars"]]
    # The "main" size is the one carrying the most visible characters.
    counts: Counter = Counter()
    for s in spans:
        counts[round(s["size"], 1)] += sum(1 for c in s["chars"] if not c["c"].isspace())
    main_size = counts.most_common(1)[0][0] if counts else spans[0]["size"]
    main_oy = next(s["origin"][1] for s in spans if round(s["size"], 1) == main_size)
    word_gap = main_size * (DISPLAY_WORD_GAP if main_size >= DISPLAY_SIZE_MIN else WORD_GAP)

    words: list[Word] = []
    parts: list[tuple[str, str]] = []
    box: list[float] = []
    w_size, w_bold = main_size, False

    def flush() -> None:
        nonlocal parts, box
        if parts:
            words.append(Word(box[0], box[1], box[2], box[3], _render_word(parts), w_size, w_bold))
        parts, box = [], []

    for s in spans:
        role = _span_role(s, main_size, main_oy)
        for c in s["chars"]:
            ch = c["c"]
            x0, y0, x1, y1 = c["bbox"]
            if ch.isspace():
                flush()
                continue
            # A visible gap with no space character (common around maths symbols) also ends a word.
            if parts and x0 - box[2] > word_gap:
                flush()
            if not parts:
                box = [x0, y0, x1, y1]
                w_size, w_bold = s["size"], _is_bold(s)
            else:
                box = [min(box[0], x0), min(box[1], y0), max(box[2], x1), max(box[3], y1)]
            parts.append((role, ch))
    flush()
    return words, main_oy


def _merge_same_baseline(lines: list[Line]) -> list[Line]:
    """PyMuPDF sometimes splits one visual line (e.g. "6.1" + "k-Nearest Neighbours"). Merge them."""
    merged: list[Line] = []
    for line in sorted(lines, key=lambda l: (round(l.baseline, 1), l.x0)):
        if line.rotated:
            merged.append(line)
            continue
        for m in merged:
            if not m.rotated and abs(m.baseline - line.baseline) < 1.5:
                m.words = sorted(m.words + line.words, key=lambda w: w.x0)
                break
        else:
            merged.append(line)
    return sorted(merged, key=lambda l: (l.y0, l.x0))


def read_page(page: pymupdf.Page) -> PageData:
    number = page.number + 1
    lines: list[Line] = []
    for block in page.get_text("rawdict")["blocks"]:
        for raw_line in block.get("lines", []):
            spans = [s for s in raw_line["spans"] if s["chars"]]
            if not spans:
                continue
            dx, dy = raw_line["dir"]
            if abs(dx - 1.0) > 0.01:  # rotated text, e.g. a vertical row label in a table
                text = "".join(c["c"] for s in spans for c in s["chars"]).strip()
                if text:
                    x0, y0, x1, y1 = raw_line["bbox"]
                    word = Word(x0, y0, x1, y1, text, spans[0]["size"], _is_bold(spans[0]))
                    lines.append(Line(number, [word], baseline=y1, rotated=True))
                continue
            words, baseline = _words_from_raw_line(raw_line)
            if words:
                lines.append(Line(number, words, baseline))

    lines = _merge_same_baseline(lines)
    # Drop running headers (top) and page numbers (bottom).
    lines = [l for l in lines if l.y1 > HEADER_BOTTOM and l.y0 < FOOTER_TOP]

    hrules, vrules, boxes, drawings = [], [], [], []
    for d in page.get_drawings():
        r = d["rect"]
        drawings.append(r)
        color, fill = d.get("color"), d.get("fill")
        if d["type"] == "s" and color and max(color) < 0.1:  # black stroke
            if r.height < 1.5 and r.width > 15:
                hrules.append((r, d.get("width") or 0.0))
            elif r.width < 1.5 and r.height > 5:
                vrules.append(r)
        # Box frames are filled with a saturated colour (blue or orange) and span the text width.
        # Plot backgrounds are white or pale, so they are not mistaken for boxes.
        if (d["type"] == "f" and fill and max(fill) - min(fill) > 0.3
                and r.width > 300 and r.height > 10 and r.x0 > 20):
            boxes.append(r)

    body_right = sorted(l.x1 for l in lines if l.size >= BODY_SIZE_MIN and l.x1 > page.rect.width * 0.8)
    text_right = body_right[len(body_right) // 2] if body_right else page.rect.width - 50

    return PageData(number, page.rect.width, page.rect.height, lines, hrules, vrules, boxes,
                    drawings, text_right)
