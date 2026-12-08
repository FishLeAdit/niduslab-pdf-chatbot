"""Report words and numbers printed in a figure that its description never mentions.

Run:  python -m ingest.check_figure_words      (after python -m ingest.extract)

The raw figure words are not put into the chunks (their order is jumbled), so
this checks whether anything is lost by that. It compares single words and
numbers only: it cannot tell whether a description puts them in the right place.
It changes nothing. Axis tick numbers are often reported; judge them by eye.
"""

from __future__ import annotations

import json
import re
import sys

from ingest.chunk import DEFAULT_BOOK, DEFAULT_DESCRIPTIONS, load_descriptions

NUMBER_RE = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w]|\.\d)")
WORD_RE = re.compile(r"[^\W\d_]+(?:[_^]?\d+)?")  # "income", "x_1", "x1"


def _clean(text: str) -> str:
    return text.replace("−", "-").lower()


def _words(text: str) -> set[str]:
    return {w.replace("_", "").replace("^", "") for w in WORD_RE.findall(_clean(text))}


def _numbers(text: str) -> set[float]:
    return {float(n) for n in NUMBER_RE.findall(_clean(text))}


def missing(figure_text: list[str], description: str) -> tuple[list[str], list[float]]:
    """(words, numbers) found in the figure but not in its description."""
    printed = " ".join(figure_text)
    return (sorted(_words(printed) - _words(description)),
            sorted(_numbers(printed) - _numbers(description)))


def main() -> int:
    try:
        blocks = json.loads(DEFAULT_BOOK.read_text(encoding="utf-8"))["blocks"]
        descriptions = load_descriptions(DEFAULT_DESCRIPTIONS)
    except (OSError, ValueError, KeyError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    for b in (b for b in blocks if b["type"] == "figure"):
        # the caption is stored with the description, so words in either one count
        words, numbers = missing(b["figure_text"], f"{b['caption']} {descriptions[b['label']]}")
        if words or numbers:
            print(f"{b['label']} (page {b['page']})")
            if words:
                print("  words:  ", ", ".join(words))
            if numbers:
                print("  numbers:", ", ".join(f"{n:g}" for n in numbers))
        else:
            print(f"{b['label']} (page {b['page']}): nothing missing")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
