"""Joining lines of text and undoing line-end hyphenation.

LaTeX breaks long words at line ends ("re- / gression"). Some line-end
hyphens are real, though ("long- / term" is "long-term"). To decide, we use
the book's own vocabulary: words seen elsewhere in the book, away from line
ends.

0. Number words from twenty-one to ninety-nine always keep the hyphen (an
   English spelling rule, needed because a book may use such a word only once).
1. If the joined word ("regression") appears in the book, join without a hyphen.
2. Else if the hyphenated word ("high-dimensional") appears, keep the hyphen.
3. Else if both halves are real words ("long", "term"), keep the hyphen.
4. Otherwise join without a hyphen; that is the usual LaTeX case.
"""

from __future__ import annotations

import re

_TOKEN = re.compile(r"[A-Za-z][A-Za-z'’-]*[A-Za-z]|[A-Za-z]")
_HEAD_LETTERS = re.compile(r"^[A-Za-z]+")
_TAIL_LETTERS = re.compile(r"[A-Za-z]+$")
_TENS = {"twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"}
_UNITS = {"one", "two", "three", "four", "five", "six", "seven", "eight", "nine"}


def build_vocab(lines: list[list[str]]) -> set[str]:
    """Lower-case words of the book, skipping the pieces that touch a line-end hyphen."""
    vocab: set[str] = set()
    for words in lines:
        for i, w in enumerate(words):
            if i == 0:  # may be the second half of a word broken on the previous line
                continue
            if w.endswith("-"):  # first half of a broken word (also inside merged table lines)
                continue
            for tok in _TOKEN.findall(w):
                vocab.add(tok.lower())
                if "-" in tok:  # "high-dimensional" also teaches "high" and "dimensional"
                    vocab.update(p.lower() for p in tok.split("-") if p)
    return vocab


def merge_hyphen(left: str, right: str, vocab: set[str]) -> str:
    """Join ``left`` (ending in '-') with ``right`` (first word of the next line)."""
    stem = left[:-1]
    tail = _TAIL_LETTERS.search(stem)
    head = _HEAD_LETTERS.match(right)
    if not tail or not head:
        return left + right
    tail_s, head_s = tail.group().lower(), head.group().lower()
    if tail_s in _TENS and head_s in _UNITS:
        return left + right
    if tail_s + head_s in vocab:
        return stem + right
    if f"{tail_s}-{head_s}" in vocab:
        return left + right
    if len(tail_s) > 2 and tail_s in vocab and head_s in vocab:
        return left + right
    return stem + right


def join_two(a: str, b: str, vocab: set[str], sep: str = " ") -> str:
    """Append line ``b`` to text ``a``, undoing a line-end hyphen if there is one."""
    if not a:
        return b
    if not b:
        return a
    if sep == " " and len(a) >= 2 and a.endswith("-") and a[-2].isalpha():
        left_tok = a.split()[-1]
        right_tok, _, rest = b.partition(" ")
        merged = merge_hyphen(left_tok, right_tok, vocab)
        return a[: len(a) - len(left_tok)] + merged + (" " + rest if rest else "")
    if sep == " " and a.endswith(("–", "—")):  # en/em dash at a line end: no space
        return a + b
    return a + sep + b


def join_lines(texts: list[str], vocab: set[str], breaks: list[bool] | None = None) -> str:
    """Join lines into one string. ``breaks[i]`` True means start line i on a new line."""
    out = ""
    for i, t in enumerate(texts):
        sep = "\n" if breaks and breaks[i] else " "
        out = join_two(out, t.strip(), vocab, sep)
    return tidy(out)


def tidy(text: str) -> str:
    """Small clean-ups: no space before closing punctuation, single spaces."""
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" ([.,;:)])(?=\s|$)", r"\1", text)
    return text.strip()
