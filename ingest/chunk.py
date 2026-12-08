"""Stage 3: turn the extracted blocks into chunks for search.

Run:  python -m ingest.chunk      (after python -m ingest.extract)

Output: data/chunks.json

A *chunk* is what search returns and what the LLM reads. The rule is one
concept per chunk, following the book's own structure (no fixed length, no
overlap):

- a definition box or a paragraph with a bold term starts a chunk;
- a paragraph or list without a bold term joins the prose chunk before it,
  in the same section only;
- a numbered formula stays with the box or paragraph that introduces it;
- each table, figure, worked example, other box and exercise set is one chunk.

Each chunk also gets *search pieces*: the strings that will be embedded. The
embedding model silently ignores anything past 512 tokens, so a longer chunk
is indexed as several pieces that all point back to the whole chunk.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BOOK = ROOT / "data" / "book.json"
DEFAULT_DESCRIPTIONS = ROOT / "data" / "figure_descriptions.json"
DEFAULT_OUT = ROOT / "data" / "chunks.json"

EMBED_MODEL = "BAAI/bge-small-en-v1.5"
MAX_TOKENS = 512  # the model's input limit, counted with its own tokenizer

PROSE_KINDS = {"paragraph", "definition", "list"}  # chunks that later text may join


# ---------------------------------------------------------------- tables

def _is_number(text: str) -> bool:
    try:
        float(text.replace(",", "").replace(" ", ""))
        return True
    except ValueError:
        return False


def first_column_names_rows(header: list[str], rows: list[list[str]]) -> bool:
    """Can the first cell serve as the row's name? Not if it is a number or repeats."""
    if not header[0]:
        return True
    first = [row[0] for row in rows]
    return len(set(first)) == len(first) and not any(_is_number(c) for c in first)


def table_lines(header: list[str], rows: list[list[str]]) -> list[str]:
    """One line per row, with every value next to its column name."""
    named = first_column_names_rows(header, rows)
    # A named row starts with its name alone, so say once what those names are.
    lines = [f"Row names: {header[0]}"] if named and header[0] else []
    for row in rows:
        cells = [f"{h} = {v}" for h, v in zip(header, row)]
        lines.append(f"{row[0]}: " + " | ".join(cells[1:]) if named else " | ".join(cells))
    return lines


# ---------------------------------------------------------------- chunks

def _new_chunk(block: dict, text: str) -> dict:
    return {"id": "", "section": block["section"], "page": block["page"], "pages": list(block["pages"]),
            "type": block["type"], "label": block["label"], "kind": block["kind"],
            "title": block["title"], "block_ids": [block["id"]], "text": text}


def _absorb(chunk: dict, block: dict) -> None:
    chunk["block_ids"].append(block["id"])
    chunk["pages"] = sorted(set(chunk["pages"]) | set(block["pages"]))


def _block_text(block: dict, descriptions: dict[str, str]) -> str:
    if block["type"] == "table":
        return "\n".join([f"{block['label']}. {block['caption']}"] + table_lines(block["header"], block["rows"]))
    if block["type"] == "figure":
        if block["label"] not in descriptions:
            raise ValueError(f"No saved description for {block['label']}. Run python -m ingest.describe_figures.")
        return f"{block['label']}. {block['caption']}\n{descriptions[block['label']]}"
    return block["text"]


def _joins_previous(block: dict) -> bool:
    if block["section"] == "Title page":  # a few short lines: keep them together
        return True
    return block["kind"] in ("paragraph", "list") and not block["title"]


def build_chunks(blocks: list[dict], descriptions: dict[str, str]) -> list[dict]:
    """Group blocks (in reading order) into chunks. `descriptions` maps figure label -> text."""
    chunks: list[dict] = []
    chunk_of: dict[str, dict] = {}  # block id -> chunk holding it
    open_chunk: dict | None = None  # the last prose chunk, which may still grow

    for block in blocks:
        same_section = open_chunk is not None and open_chunk["section"] == block["section"]

        if block["type"] == "formula":
            numbered = f"{block['text']}  ({block['label']})"
            if block.get("inside"):  # the box text already holds the formula: just number it
                chunk = chunk_of[block["inside"]]
                printed = f"{block['text']} ({block['label'].split()[-1]})"  # as in the box
                if printed not in chunk["text"]:
                    raise ValueError(f"{block['label']} not found in the box that contains it")
                chunk["text"] = chunk["text"].replace(printed, numbered, 1)
                _absorb(chunk, block)
            elif same_section:  # join the paragraph that introduces it
                chunk = open_chunk
                chunk["text"] += "\n" + numbered
                _absorb(chunk, block)
            else:
                chunk = open_chunk = _new_chunk(block, numbered)
                chunks.append(chunk)
            # The source of a formula chunk points at the formula itself.
            chunk.update(type="formula", label=block["label"], page=block["page"])

        elif _joins_previous(block) and same_section:
            chunk = open_chunk
            chunk["text"] += "\n" + block["text"]
            _absorb(chunk, block)

        else:
            chunk = _new_chunk(block, _block_text(block, descriptions))
            chunks.append(chunk)
            if block["type"] == "text":  # a table or figure floats, so it does not end the prose
                open_chunk = chunk if block["kind"] in PROSE_KINDS else None

        chunk_of[block["id"]] = chunk

    for i, chunk in enumerate(chunks, 1):
        chunk["id"] = f"c{i:03d}"
    return chunks


# ---------------------------------------------------------------- search pieces

def search_pieces(chunk: dict, count_tokens: Callable[[str], int], limit: int = MAX_TOKENS) -> list[str]:
    """The strings to embed for one chunk. Each fits the limit and starts with the section
    heading (plus label and caption for a table or figure). Splits only between lines."""
    head = [chunk["section"]]
    body = [line for line in chunk["text"].split("\n") if line.strip()]
    if chunk["type"] in ("table", "figure"):
        head.append(body.pop(0))

    groups: list[list[str]] = [[]]
    for line in body:
        if groups[-1] and count_tokens("\n".join(head + groups[-1] + [line])) > limit:
            groups.append([])
        groups[-1].append(line)

    pieces = ["\n".join(head + group) for group in groups]
    if any(count_tokens(p) > limit for p in pieces):
        raise ValueError(f"{chunk['id']}: one line is too long to fit in {limit} tokens")
    return pieces


def token_counter(model: str = EMBED_MODEL) -> Callable[[str], int]:
    """Count tokens exactly as the embedding model does, including its two marker tokens."""
    from transformers import AutoTokenizer  # slow import, only needed here

    tokenizer = AutoTokenizer.from_pretrained(model)
    return lambda text: len(tokenizer(text, verbose=False)["input_ids"])


# ---------------------------------------------------------------- main

def load_descriptions(path: Path) -> dict[str, str]:
    return {d["label"]: d["description"] for d in json.loads(path.read_text(encoding="utf-8"))}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Group the extracted blocks into chunks for search.")
    ap.add_argument("--book", type=Path, default=DEFAULT_BOOK)
    ap.add_argument("--descriptions", type=Path, default=DEFAULT_DESCRIPTIONS)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args(argv)

    try:
        blocks = json.loads(args.book.read_text(encoding="utf-8"))["blocks"]
        chunks = build_chunks(blocks, load_descriptions(args.descriptions))
        count = token_counter()
        for chunk in chunks:
            chunk["pieces"] = search_pieces(chunk, count)
    except (OSError, ValueError, KeyError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    args.out.write_text(json.dumps({"embed_model": EMBED_MODEL, "chunks": chunks},
                                   ensure_ascii=False, indent=2), encoding="utf-8")
    sizes = [count(p) for c in chunks for p in c["pieces"]]
    print(f"Wrote {len(chunks)} chunks to {args.out}")
    print(f"  types: {dict(Counter(c['type'] for c in chunks))}")
    print(f"  search pieces: {len(sizes)}, largest {max(sizes)} tokens (limit {MAX_TOKENS})")
    split = [f"{c['label']} ({len(c['pieces'])})" for c in chunks if len(c["pieces"]) > 1]
    print(f"  split into several pieces: {', '.join(split) or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
