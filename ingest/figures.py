"""Find and crop figures.

The figures are vector drawings, not embedded images, so we render a region
of the page to PNG. The caption sits below the figure, so the figure is the
strip between the caption and whatever lies above it: body text (10pt), a
box, a table or another caption. Inside that strip we take the union of the
drawings and the small text (tick labels, node labels) as the crop.
"""

from __future__ import annotations

from pathlib import Path

import pymupdf

from ingest.layout import BODY_SIZE_MIN, HEADER_BOTTOM, Line, PageData

PAD = 4.0  # points of white space kept around the crop
DPI = 200  # sharp enough for a vision model to read tick labels


def figure_rect(pd: PageData, caption_top: float, blockers: list[pymupdf.Rect],
                free: list[Line]) -> tuple[pymupdf.Rect, list[Line]]:
    """Return the crop rectangle and the text lines inside the figure."""
    top = HEADER_BOTTOM
    for line in free:
        if line.y1 <= caption_top and line.size >= BODY_SIZE_MIN:
            top = max(top, line.y1)
    for r in blockers:  # boxes, tables and other captions above this caption
        if r.y1 <= caption_top + 1:
            top = max(top, r.y1)

    inside = [d for d in pd.drawings if d.y0 >= top - 0.5 and d.y1 <= caption_top + 0.5
              and d.width < pd.width * 0.95]
    labels = [l for l in free if l.y0 >= top - 0.5 and l.y1 <= caption_top + 0.5 and l.size < BODY_SIZE_MIN]

    rect = pymupdf.Rect()
    for r in inside:
        rect |= r
    for l in labels:
        rect |= pymupdf.Rect(l.x0, l.y0, l.x1, l.y1)
    if rect.is_empty:  # nothing found: fall back to the whole strip
        rect = pymupdf.Rect(40, top, pd.width - 40, caption_top)
    rect = pymupdf.Rect(rect.x0 - PAD, rect.y0 - PAD, rect.x1 + PAD, rect.y1 + PAD)
    rect &= pymupdf.Rect(0, top, pd.width, caption_top)
    return rect, labels


def save_crop(page: pymupdf.Page, rect: pymupdf.Rect, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    page.get_pixmap(clip=rect, dpi=DPI).save(str(path))
