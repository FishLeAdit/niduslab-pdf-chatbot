"""Keyword search (BM25), used alongside the embeddings.

BM25 scores a text by the words it shares with the question. A rare word counts
for more than a common one, repeating a word helps less each time, and long
texts are discounted. It knows nothing about meaning, which is why it
complements the embeddings: it catches exact words, symbols and names.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter

K1 = 1.2  # how quickly repeats of a word stop helping   (Lucene's default)
B = 0.75  # how strongly long texts are discounted       (Lucene's default)

# A number with dots ("3.1.1", "0.5") or any run of letters and digits, one character included.
TOKEN_RE = re.compile(r"\d+(?:\.\d+)+|[^\W_]+")

# British -> American. The same function runs on the book and on the question, so a rule
# that also rewrites an unrelated word ("precise" -> "precize") does no harm.
SPELLING_RULES = [
    (re.compile(r"^(\w{3,})is(e|ed|es|er|ers|ing|able|ation|ations)$"), r"\1iz\2"),  # regularisation
    (re.compile(r"^(\w{3,})ys(e|ed|es|er|ing)$"), r"\1yz\2"),  # analyse
    (re.compile(r"^(\w{3,})our(s|ed|ing|al|hood|ful|ite)?$"), r"\1or\2"),  # neighbour, not "four"
    (re.compile(r"^(\w{2,}el)l(ed|ing|er|ers)$"), r"\1\2"),  # modelling, labelled
    (re.compile(r"^(\w*)metre(s?)$"), r"\1meter\2"),
    (re.compile(r"^(\w*)centre(s?)$"), r"\1center\2"),
    (re.compile(r"^(\w*)centred$"), r"\1centered"),
    (re.compile(r"^grey$"), "gray"),
]


def _american(word: str) -> str:
    for pattern, replacement in SPELLING_RULES:
        word, changed = pattern.subn(replacement, word)
        if changed:
            break
    return word


def _without_accents(word: str) -> str:
    if len(word) == 1:  # a lone accented letter is a symbol: "ŷ" (predicted) is not "y"
        return word
    return "".join(c for c in unicodedata.normalize("NFKD", word) if not unicodedata.combining(c))


def tokenize(text: str) -> list[str]:
    """Lower-case words with accents removed ("Naïve" -> "naive") and one spelling."""
    words = TOKEN_RE.findall(unicodedata.normalize("NFKC", text).lower())
    return [_american(_without_accents(word)) for word in words]


class BM25:
    def __init__(self, documents: list[str]):
        self.counts = [Counter(tokenize(d)) for d in documents]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.average = sum(self.lengths) / len(self.lengths)
        self.documents_with = Counter(word for c in self.counts for word in c)

    def scores(self, query: str) -> list[float]:
        """One score per document; 0 means it shares no word with the query."""
        total = len(self.counts)
        scores = [0.0] * total
        for word in set(tokenize(query)):
            found = self.documents_with.get(word, 0)
            if not found:
                continue
            rarity = math.log(1 + (total - found + 0.5) / (found + 0.5))
            for i, counts in enumerate(self.counts):
                n = counts.get(word, 0)
                if n:
                    length = 1 - B + B * self.lengths[i] / self.average
                    scores[i] += rarity * n * (K1 + 1) / (n + K1 * length)
        return scores
