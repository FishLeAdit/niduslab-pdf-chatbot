"""Stage 1: extract the book into structured blocks.

Run:  python -m ingest.extract  [--pdf data/Machine_Learning_Essentials.pdf]

Output:
- data/book.json              every block in reading order (text, tables, figures, formulas)
- data/figures/*.png          one crop per figure
- data/extraction_review.md   tables and figures side by side, for checking by eye

A *block* is a piece of the book that must never be split later:
a paragraph, a boxed definition, a worked example, a Key Idea, a chapter
summary, one chapter's exercises, a table, a figure or a numbered formula.
Each block carries its section, its PDF page(s) (1-based) and, for tables,
figures and formulas, its label.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import pymupdf

from ingest.figures import figure_rect, save_crop
from ingest.formulas import as_line, find_formulas
from ingest.layout import BODY_SIZE_MIN, Line, PageData, read_page
from ingest.tables import extract_table, to_markdown
from ingest.text_utils import build_vocab, join_lines

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PDF = ROOT / "data" / "Machine_Learning_Essentials.pdf"
DEFAULT_OUT = ROOT / "data" / "book.json"
DEFAULT_FIG_DIR = ROOT / "data" / "figures"
DEFAULT_REVIEW = ROOT / "data" / "extraction_review.md"

CAPTION_RE = re.compile(r"^(Table|Figure) ((?:\d+|[A-Z])\.\d+\.\d+)\.(?:\s|$)")
SECTION_RE = re.compile(r"^((?:\d+|[A-Z])\.\d+)\s+(.+)$")
LIST_ITEM_RE = re.compile(r"^(\d+\.|•)\s")  # numbered or bulleted list item
DEFINITION_TITLE_RE = re.compile(r"^(Definition [A-Z0-9.]+ \(.*?\))")
PARA_GAP = 5.0  # a vertical gap bigger than this (points) between lines starts a new paragraph
PAGE_TOP = 60.0  # a box starting above this y is at the top of the text area


# ---------------------------------------------------------------- headings

def heading_kind(line: Line):
    """Classify a line as a heading by font size and boldness, or return None."""
    t, size = line.text, line.size
    if size > 40 and re.fullmatch(r"\d+|[A-Z]", t):
        return ("chapter_number", t)
    if 20 < size < 30 and line.bold_start:
        return ("big_title", t)
    if 13 < size < 16 and line.bold_start:
        if t == "Exercises":
            return ("exercises", t)
        m = SECTION_RE.match(t)
        if m:
            return ("section", f"{m.group(1)} {m.group(2)}")
    return None


def section_titles(pages: list[PageData]) -> dict[str, str]:
    """Map a section number ("3.4") to its full heading ("3.4 The Bias–Variance Trade-off")."""
    out = {}
    for pd in pages:
        for line in pd.lines:
            h = heading_kind(line)
            if h and h[0] == "section":
                out[h[1].split(" ", 1)[0]] = h[1]
    return out


# ---------------------------------------------------------------- captions

@dataclass
class Caption:
    kind: str  # "Table" or "Figure"
    number: str  # "1.2.1"
    text: str  # caption without the label
    lines: list[Line]
    rect: pymupdf.Rect

    @property
    def label(self) -> str:
        return f"{self.kind} {self.number}"


def find_captions(free: list[Line], vocab: set[str]) -> list[Caption]:
    caps = []
    ordered = sorted(free, key=lambda l: l.y0)
    for i, line in enumerate(ordered):
        m = CAPTION_RE.match(line.text)
        if not (m and line.bold_start):
            continue
        lines = [line]
        for nxt in ordered[i + 1:]:  # a long caption wraps onto following small lines
            if nxt.y0 - lines[-1].y1 < 4.5 and nxt.size < BODY_SIZE_MIN and not nxt.bold_start:
                lines.append(nxt)
            else:
                break
        full = join_lines([l.text for l in lines], vocab)
        rect = pymupdf.Rect(min(l.x0 for l in lines), min(l.y0 for l in lines),
                            max(l.x1 for l in lines), max(l.y1 for l in lines))
        caps.append(Caption(m.group(1), m.group(2), full[m.end():].strip(), lines, rect))
    return caps


# ---------------------------------------------------------------- boxes

def box_kind(lines: list[Line]) -> tuple[str, str]:
    """Kind and title of a coloured box, from its first line."""
    first = lines[0].text if lines else ""
    m = DEFINITION_TITLE_RE.match(first)
    if m:
        return "definition", m.group(1)
    if first.startswith("Worked Example"):
        return "worked_example", first
    if first.startswith("Key Idea"):
        return "key_idea", "Key Idea"
    if first.startswith("Chapter Summary"):
        return "summary", "Chapter Summary"
    bold = [w.text for w in lines[0].words if w.bold] if lines else []
    return "callout", " ".join(bold).rstrip(".")


# ---------------------------------------------------------------- page items

@dataclass
class Item:
    y0: float
    kind: str  # "line", "box", "table", "figure", "formula"
    data: object


def page_items(doc: pymupdf.Document, pd: PageData, vocab: set[str], fig_dir: Path) -> list[Item]:
    """Split one page into regions (tables, figures, formulas, boxes) and loose lines."""
    free = [l for l in pd.lines]
    items: list[Item] = []

    def consume(lines: list[Line]) -> None:
        ids = {id(l) for l in lines}
        free[:] = [l for l in free if id(l) not in ids]

    captions = find_captions(free, vocab)
    taken: list[pymupdf.Rect] = []  # areas already used (for figure boundaries)

    for cap in (c for c in captions if c.kind == "Table"):
        consume(cap.lines)
        res = extract_table(pd, cap.rect.y1, free, vocab)
        if res is None:
            print(f"  WARNING page {pd.number}: no table body found for {cap.label}", file=sys.stderr)
            continue
        consume(res.lines)
        rect = cap.rect | res.bbox
        taken.append(rect)
        items.append(Item(cap.rect.y0, "table", {
            "label": cap.label, "number": cap.number, "caption": cap.text,
            "header": res.header, "rows": res.rows, "bbox": rect}))

    fig_caps = [c for c in captions if c.kind == "Figure"]
    for cap in fig_caps:
        consume(cap.lines)
    for cap in fig_caps:
        blockers = pd.boxes + taken + [c.rect for c in fig_caps if c is not cap]
        rect, labels = figure_rect(pd, cap.rect.y0, blockers, free)
        consume(labels)
        image = fig_dir / f"figure_{cap.number}.png"
        save_crop(doc[pd.number - 1], rect, image)
        taken.append(rect | cap.rect)
        items.append(Item(rect.y0, "figure", {
            "label": cap.label, "number": cap.number, "caption": cap.text,
            "image": image, "figure_text": [l.text for l in labels], "bbox": rect | cap.rect}))

    for f in find_formulas(pd, free):
        consume(f.lines)
        stand_in = as_line(f, pd.number)  # lets a box that contains the formula keep it in its text
        free.append(stand_in)
        items.append(Item(f.bbox.y0, "formula", {"formula": f, "line": stand_in}))

    for rect in pd.boxes:
        inside = [l for l in free if rect.x0 - 2 <= (l.x0 + l.x1) / 2 <= rect.x1 + 2 and rect.y0 <= l.cy <= rect.y1]
        if not inside:
            continue
        consume(inside)
        items.append(Item(rect.y0, "box", {"rect": rect, "lines": sorted(inside, key=lambda l: l.y0)}))

    items += [Item(l.y0, "line", l) for l in free if not l.is_formula]
    return sorted(items, key=lambda it: it.y0)


# ---------------------------------------------------------------- building blocks

class BlockBuilder:
    """Walks the page items in reading order and keeps track of the current section."""

    def __init__(self, pages: list[PageData], vocab: set[str], sections: dict[str, str]):
        self.pages = {pd.number: pd for pd in pages}
        self.vocab = vocab
        self.sections = sections
        self.blocks: list[dict] = []
        self.lines_of: dict[str, list[Line]] = {}  # block id -> its lines (text is built at the end)
        self.section = "Title page"
        self.chapter: str | None = None
        self.chapter_heading = ""  # e.g. "1 What Is Machine Learning?"
        self.mode = "normal"  # "normal", "exercises" or "contents"
        self.para: dict | None = None  # the paragraph (or exercises/list block) still open
        self.float_since_line = False  # a table/figure came between the open paragraph and now
        self.last_box: dict | None = None
        self.last_box_bottom = 0.0
        self.pending: dict | None = None  # chapter number/title lines not yet turned into a section
        self.box_of_formula: dict[int, str] = {}  # id(formula stand-in line) -> id of the box holding it
        self.current_page = 0

    # -- helpers
    def new_block(self, type_: str, kind: str, page: int, bbox, **extra) -> dict:
        block = {"id": f"b{len(self.blocks) + 1:04d}", "type": type_, "kind": kind,
                 "section": self.section, "page": page, "pages": [page], "label": "", "title": "",
                 "text": "", "bbox": [round(v, 1) for v in bbox], **extra}
        self.blocks.append(block)
        return block

    def add_line(self, block: dict, line: Line) -> None:
        self.lines_of.setdefault(block["id"], []).append(line)
        if line.page not in block["pages"]:
            block["pages"].append(line.page)

    def close_para(self) -> None:
        self.para = None

    def flush_heading(self) -> None:
        if not self.pending:
            return
        num, title = self.pending["num"], " ".join(self.pending["titles"])
        if num:
            self.section, self.chapter, self.mode = f"{num} {title}", num, "normal"
            self.chapter_heading = self.section
        else:
            self.section = title
            self.mode = "contents" if title == "Contents" else "normal"
        self.pending = None

    def float_section(self, number: str) -> str:
        """Tables and figures float, so take the section from the label: Figure 3.4.1 -> 3.4."""
        return self.sections.get(number.rsplit(".", 1)[0], self.section)

    # -- items
    def on_item(self, item: Item) -> None:
        if item.kind == "line":
            h = heading_kind(item.data)
            if h:
                self.on_heading(h)
                return
        self.flush_heading()
        if self.mode == "contents":
            return
        getattr(self, f"on_{item.kind}")(item.data)

    def on_heading(self, h) -> None:
        self.close_para()
        kind, text = h
        if kind == "chapter_number":
            self.flush_heading()
            self.pending = {"num": text, "titles": []}
        elif kind == "big_title":
            if self.pending is None:
                self.pending = {"num": None, "titles": []}
            self.pending["titles"].append(text)
        else:
            self.flush_heading()
            if kind == "section":
                self.section, self.mode = text, "normal"
            else:  # exercises
                self.section = f"Chapter {self.chapter} Exercises" if self.chapter else "Exercises"
                self.mode = "exercises"

    def on_line(self, line: Line) -> None:
        if self.mode == "exercises":
            if self.para is None:
                self.para = self.new_block("text", "exercises", line.page, (line.x0, line.y0, line.x1, line.y1),
                                           title=self.section)
            self.add_line(self.para, line)
            return

        is_item = bool(LIST_ITEM_RE.match(line.text)) and not line.bold_start
        if self.para is not None and self.continues(line, is_item):
            self.add_line(self.para, line)
        else:
            kind = "list" if is_item else "paragraph"
            term = ""
            if line.bold_start:
                bold = []
                for w in line.words:
                    if not w.bold:
                        break
                    bold.append(w.text)
                term = " ".join(bold).rstrip(".")
            self.para = self.new_block("text", kind, line.page, (line.x0, line.y0, line.x1, line.y1), title=term)
            self.add_line(self.para, line)
        self.float_since_line = False

    def continues(self, line: Line, is_item: bool) -> bool:
        """Does this line continue the open paragraph?"""
        prev = self.lines_of[self.para["id"]][-1]
        if line.bold_start and line.size < 13:  # a bold term ("Model.") opens a new paragraph
            return False
        if is_item:
            return self.para["kind"] == "list"
        if prev.page == line.page and not self.float_since_line:
            return line.y0 - prev.y1 <= PARA_GAP
        # Across a page break or a figure/table: continue only if the previous line was full width.
        return prev.x1 >= self.pages[prev.page].text_right - 8

    def on_box(self, data: dict) -> None:
        self.close_para()
        rect, lines = data["rect"], data["lines"]
        page = lines[0].page
        kind, title = box_kind(lines)
        continued = (rect.y0 < PAGE_TOP and kind == "callout" and not lines[0].bold_start
                     and self.last_box is not None and self.last_box["pages"][-1] == page - 1
                     and self.last_box_bottom > self.pages[page - 1].height - 80)
        if continued:  # a box broken across pages: append to the one started on the previous page
            block = self.last_box
        else:
            block = self.new_block("text", kind, page, rect, title=title)
            if kind == "summary":  # it covers the whole chapter, not just the section it follows
                block["section"] = self.chapter_heading
            self.last_box = block
        for line in lines:
            self.add_line(block, line)
        self.last_box_bottom = rect.y1
        for line in lines:
            if line.is_formula:
                self.box_of_formula[id(line)] = block["id"]

    def on_formula(self, data: dict) -> None:
        # A formula inside a box is already part of the box text; it also gets its own block,
        # with "inside" pointing at the box so later stages can avoid double counting.
        f, inside = data["formula"], self.box_of_formula.get(id(data["line"]))
        if inside is None:
            self.close_para()
        self.new_block("formula", "equation", self.current_page, f.bbox, label=f"Equation {f.number}",
                       title=f"Equation {f.number}", text=f.text, inside=inside)

    def on_table(self, t: dict) -> None:
        self.float_since_line = True
        md = to_markdown(t["header"], t["rows"])
        block = self.new_block("table", "table", self.current_page, t["bbox"], label=t["label"], title=t["label"],
                               caption=t["caption"], header=t["header"], rows=t["rows"], markdown=md,
                               text=f"{t['label']}. {t['caption']}\n{md}")
        block["section"] = self.float_section(t["number"])

    def on_figure(self, f: dict) -> None:
        self.float_since_line = True
        words = " | ".join(f["figure_text"])
        image = f["image"].resolve()
        image = image.relative_to(ROOT).as_posix() if image.is_relative_to(ROOT) else image.as_posix()
        block = self.new_block("figure", "figure", self.current_page, f["bbox"], label=f["label"],
                               title=f["label"], caption=f["caption"], image=image,
                               figure_text=f["figure_text"],
                               text=f"{f['label']}. {f['caption']}" + (f"\nText in figure: {words}" if words else ""))
        block["section"] = self.float_section(f["number"])

    # -- finish
    def finish(self) -> list[dict]:
        for block in self.blocks:
            lines = self.lines_of.get(block["id"])
            if not lines:
                continue
            breaks = []
            for i, l in enumerate(lines):
                prev = lines[i - 1] if i else None
                breaks.append(bool(i) and (
                    l.text.startswith("•") or l.is_formula or (prev is not None and prev.is_formula)
                    or (block["kind"] in ("worked_example", "summary") and i == 1)
                    or (block["kind"] == "exercises" and l.bold_start)
                    or (block["kind"] == "list" and bool(LIST_ITEM_RE.match(l.text)))))
            block["text"] = join_lines([l.text for l in lines], self.vocab, breaks)
        return self.blocks


# ---------------------------------------------------------------- review file

def write_review(blocks: list[dict], path: Path) -> None:
    out = ["# Extraction review", "",
           "Generated by `python -m ingest.extract`. Compare each table and figure with the PDF page.", ""]
    kinds: dict[str, int] = {}
    for b in blocks:
        kinds[b["kind"]] = kinds.get(b["kind"], 0) + 1
    out += ["## Block counts", "", "| kind | count |", "|---|---|"]
    out += [f"| {k} | {v} |" for k, v in sorted(kinds.items())]
    out += ["", "## Tables", ""]
    for b in (b for b in blocks if b["type"] == "table"):
        out += [f"### {b['label']} (PDF page {b['page']}, section {b['section']})", "",
                f"*{b['caption']}*", "", b["markdown"], ""]
    out += ["## Figures", ""]
    for b in (b for b in blocks if b["type"] == "figure"):
        rel = Path(os.path.relpath(ROOT / b["image"], path.parent)).as_posix()
        out += [f"### {b['label']} (PDF page {b['page']}, section {b['section']})", "",
                f"*{b['caption']}*", "", f"![{b['label']}]({rel})", "",
                "Text found in the figure: " + (" | ".join(b["figure_text"]) or "(none)"), ""]
    out += ["## Formulas", ""]
    for b in (b for b in blocks if b["type"] == "formula"):
        out += [f"- **{b['label']}** (page {b['page']}, {b['section']}): `{b['text']}`"]
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- main

def extract(pdf_path: Path, out_json: Path, fig_dir: Path, review: Path | None) -> list[dict]:
    doc = pymupdf.open(pdf_path)
    pages = [read_page(p) for p in doc]
    vocab = build_vocab([[w.text for w in l.words] for pd in pages for l in pd.lines if not l.rotated])
    builder = BlockBuilder(pages, vocab, section_titles(pages))
    for pd in pages:
        builder.current_page = pd.number
        for item in page_items(doc, pd, vocab, fig_dir):
            builder.on_item(item)
    builder.flush_heading()
    blocks = builder.finish()

    out_json.parent.mkdir(parents=True, exist_ok=True)
    payload = {"source": pdf_path.name, "page_count": len(doc), "blocks": blocks}
    out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    if review:
        write_review(blocks, review)
    return blocks


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Extract the book into data/book.json and figure crops.")
    ap.add_argument("--pdf", type=Path, default=DEFAULT_PDF)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--figures", type=Path, default=DEFAULT_FIG_DIR)
    ap.add_argument("--review", type=Path, default=DEFAULT_REVIEW)
    args = ap.parse_args(argv)

    if not args.pdf.is_file():
        print(f"Error: PDF not found at {args.pdf}. Put the book there or pass --pdf.", file=sys.stderr)
        return 1
    try:
        blocks = extract(args.pdf, args.out, args.figures, args.review)
    except (pymupdf.FileDataError, RuntimeError) as exc:
        print(f"Error: could not read {args.pdf}: {exc}", file=sys.stderr)
        return 1

    counts: dict[str, int] = {}
    for b in blocks:
        counts[b["type"]] = counts.get(b["type"], 0) + 1
    print(f"Wrote {len(blocks)} blocks to {args.out}  ({counts})")
    print(f"Figures in {args.figures}, review file {args.review}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
