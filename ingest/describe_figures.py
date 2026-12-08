"""Stage 2: turn each figure crop into searchable text.

Run after ingest.extract:
    python -m ingest.describe_figures                          describe figures not done yet
    python -m ingest.describe_figures --only "Figure 1.2.3"    redo one figure
    python -m ingest.describe_figures --force                  redo all of them

Output: data/figure_descriptions.json, which is committed so the app never needs
a vision model at run time, and data/figure_review.md, which shows each crop next
to its description for checking by eye (edit the JSON, not this file). A saved description is never overwritten unless you
ask with --only or --force, so corrections made by hand are safe.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from app.llm import LLMError, generate, load_settings

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BOOK = ROOT / "data" / "book.json"
DEFAULT_OUT = ROOT / "data" / "figure_descriptions.json"

# General instructions only: nothing here may be specific to this book's figures.
PROMPT = """You are writing a text version of one figure from a textbook, so that a search \
system and a reader who cannot see the image can answer questions about it.

Caption: {caption}

Words found inside the figure by the PDF reader. Use them for exact spelling and numbers. \
Their order says nothing about the layout:
{words}

Describe only what is drawn in the image. Do not add background knowledge or explanations \
that the figure and caption do not show. Include:
1. One sentence saying what kind of figure it is and what it shows.
2. Every label: titles, axis names and their ranges, legend entries, boxes, nodes, regions.
3. Every value that is written or can be read from an axis. Say "about" when you are \
estimating a value from its position.
4. Every relationship, as full sentences. For arrows and connectors, say what points to what \
and any text on the arrow. For trees and flowcharts, list every path from the start to each \
end node, giving the question and the branch taken at each step. For plots, say what each \
line, curve or group of points does: its trend, high and low points, and crossings. State \
what colours, line styles or marker shapes stand for.

If something is unreadable or ambiguous, say so instead of guessing.
Write plain text with short paragraphs or "-" bullets. Start directly with the description."""


def build_prompt(figure: dict) -> str:
    words = " | ".join(figure.get("figure_text", [])) or "(none)"
    return PROMPT.format(caption=figure["caption"], words=words)


def load_saved(path: Path) -> dict[str, dict]:
    if not path.is_file():
        return {}
    return {entry["label"]: entry for entry in json.loads(path.read_text(encoding="utf-8"))}


def save(path: Path, entries: dict[str, dict], order: list[str]) -> None:
    """Write the entries in book order."""
    ordered = [entries[label] for label in order if label in entries]
    tmp = path.with_suffix(".tmp")  # write fully, then swap, so a crash cannot damage the file
    tmp.write_text(json.dumps(ordered, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def write_review(out: Path, path: Path) -> None:
    """Put each crop next to its saved description, for checking by eye."""
    lines = ["# Figure description review", "",
             f"Generated from `{out.name}`. Correct mistakes in that file, not here.", ""]
    for e in load_saved(out).values():
        number = e["label"].split()[-1]
        lines += [f"## {e['label']} (PDF page {e['page']})", "", f"*{e['caption']}*", "",
                  f"![{e['label']}](figures/figure_{number}.png)", "", e["description"], ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def describe_figures(book: Path, out: Path, model: str, ask, only: str | None = None,
                     force: bool = False) -> list[str]:
    """Describe the figures that need it. Return the labels that failed.

    `ask(prompt, png_bytes) -> str` calls the vision model.
    """
    blocks = json.loads(book.read_text(encoding="utf-8"))["blocks"]
    figures = [b for b in blocks if b["type"] == "figure"]
    order = [f["label"] for f in figures]
    if only and only not in order:
        raise ValueError(f"No figure called {only!r}. Labels look like {order[:1]}.")

    saved = load_saved(out)
    failed = []
    for figure in figures:
        label = figure["label"]
        if only and label != only:
            continue
        try:
            png = (ROOT / figure["image"]).read_bytes()
        except OSError as exc:
            print(f"{label}: cannot read the crop ({exc})", file=sys.stderr)
            failed.append(label)
            continue
        digest = hashlib.sha256(png).hexdigest()
        if label in saved and not (force or only):
            changed = saved[label]["image_sha256"] != digest
            note = " (WARNING: the crop has changed since; check it or redo with --only)" if changed else ""
            print(f"{label}: already described{note}")
            continue
        try:
            description = ask(build_prompt(figure), png)
        except LLMError as exc:
            print(f"{label}: FAILED - {exc}", file=sys.stderr)
            failed.append(label)
            continue
        saved[label] = {
            "label": label,
            "caption": figure["caption"],
            "section": figure["section"],
            "page": figure["page"],
            "model": model,
            "image_sha256": digest,
            "description": description,
        }
        save(out, saved, order)  # after every figure, so a rate limit loses nothing
        print(f"{label}: described ({len(description)} characters)")
    return failed


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Describe the figure crops with a vision model.")
    ap.add_argument("--book", type=Path, default=DEFAULT_BOOK)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--only", help='redo one figure, for example "Figure 1.2.3"')
    ap.add_argument("--force", action="store_true", help="redo every figure")
    args = ap.parse_args(argv)

    if not args.book.is_file():
        print(f"Error: {args.book} not found. Run: python -m ingest.extract", file=sys.stderr)
        return 1
    try:
        settings = load_settings()
        failed = describe_figures(args.book, args.out, settings.model,
                                  lambda prompt, png: generate(prompt, png, settings=settings),
                                  only=args.only, force=args.force)
        if args.out.is_file():
            write_review(args.out, args.out.with_name("figure_review.md"))
    except (LLMError, ValueError, KeyError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    if failed:
        print(f"\n{len(failed)} failed: {', '.join(failed)}. Run the same command again later.",
              file=sys.stderr)
        return 1
    print(f"\nDone: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
