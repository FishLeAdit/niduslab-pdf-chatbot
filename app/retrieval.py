"""Find the chunks of the book that best match a question.

Two searches run over the same search pieces:

- *embeddings*: a list of numbers (384 here) stands for the meaning of a text;
  texts about the same thing get vectors pointing the same way. The index
  (built by ``python -m ingest.index``) holds one vector per piece, and a
  question's vector is compared with each by cosine similarity;
- *keywords* (BM25, see app/bm25.py): shared words.

The two rankings are merged by position (reciprocal rank fusion). A table,
figure, equation or exercise that the question names by number goes first.

After the k best, each worked example found brings the numbered formulas of its
own section, if search missed them: an example often explains a method in words
while the formula that computes it sits just before it (the medical test and
Bayes' theorem). These extras come after the k best and do not change their order.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Callable

import chromadb
from chromadb.config import Settings

from app.bm25 import BM25
from ingest.chunk import DEFAULT_OUT as DEFAULT_CHUNKS
from ingest.chunk import EMBED_MODEL, ROOT

CHROMA_DIR = ROOT / "data" / "chroma"
COLLECTION = "book"
TOP_K = 8
# Put in front of questions only, never in front of chunks (see the BGE model card).
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
EXERCISE_RE = re.compile(r"\bexercises?\b", re.IGNORECASE)
RRF_K = 60  # the usual constant for reciprocal rank fusion

# "Table A.1.1", "Fig. 7.1.1", "equation (4.1.1)", "exercises 3.1 and 3.2"
NAMED_RE = re.compile(r"\b(table|figure|fig|equation|eqn|eq|exercise)s?\b\.?\s*"
                      r"((?:\(?\b(?:\d+|A)(?:\.\d+)+\)?(?:\s*(?:,|&|and\b|or\b)\s*)?)+)", re.IGNORECASE)
NUMBER_RE = re.compile(r"(?:\d+|A)(?:\.\d+)+", re.IGNORECASE)
LABEL_WORD = {"table": "Table", "figure": "Figure", "fig": "Figure",
              "equation": "Equation", "eqn": "Equation", "eq": "Equation"}

Embed = Callable[[list[str]], list[list[float]]]


class IndexNotReady(RuntimeError):
    """The chunks or the vector index are missing, unreadable or out of date."""


def load_chunks(path: Path = DEFAULT_CHUNKS) -> list[dict]:
    try:
        chunks = json.loads(Path(path).read_text(encoding="utf-8"))["chunks"]
        if not chunks or not all(c["id"] and c["pieces"] for c in chunks):
            raise ValueError("no usable chunks")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise IndexNotReady(f"Cannot read {path} ({exc}). Run python -m ingest.chunk.") from exc
    return chunks


def fingerprint(chunks: list[dict]) -> str:
    """Changes whenever the model or any embedded text changes, so a stale index is noticed."""
    data = [EMBED_MODEL] + [[c["id"], c["pieces"]] for c in chunks]
    return hashlib.sha256(json.dumps(data, ensure_ascii=False).encode("utf-8")).hexdigest()


def embedding_function() -> Embed:
    """Load the local embedding model. Vectors come back with length 1."""
    from sentence_transformers import SentenceTransformer  # slow import, only needed here

    model = SentenceTransformer(EMBED_MODEL, device="cpu")
    return lambda texts: model.encode(texts, normalize_embeddings=True, show_progress_bar=False).tolist()


def open_client(chroma_dir: Path):
    # Telemetry off: nothing about this project is sent anywhere.
    return chromadb.PersistentClient(path=str(chroma_dir), settings=Settings(anonymized_telemetry=False))


def best_per_chunk(hits: list[tuple[str, float]]) -> list[tuple[str, float]]:
    """Merge hits on several pieces of one chunk, keeping its best score; best first."""
    best: dict[str, float] = {}
    for chunk_id, score in hits:
        best[chunk_id] = max(score, best.get(chunk_id, score))
    return sorted(best.items(), key=lambda item: -item[1])


def merge_rankings(*rankings: list[str]) -> list[str]:
    """Reciprocal rank fusion: each ranking gives an id 1 / (60 + its position).

    Only positions are used, so scores on different scales need no weighting.
    An id near the top of either list, or fairly high in both, comes out high.
    """
    score: dict[str, float] = {}
    for ranking in rankings:
        for position, chunk_id in enumerate(ranking, 1):
            score[chunk_id] = score.get(chunk_id, 0.0) + 1.0 / (RRF_K + position)
    return sorted(score, key=lambda i: -score[i])


def named_chunks(question: str, chunks: list[dict]) -> list[str]:
    """Ids of the chunks that the question names by number, in the order named."""
    found: list[str] = []
    for word, numbers in NAMED_RE.findall(question):
        for number in NUMBER_RE.findall(numbers):
            number = number.upper()
            if word.lower() == "exercise":  # an exercise starts a line in its chapter's set
                line = re.compile(rf"^{re.escape(number)}\s", re.MULTILINE)
                matches = [c for c in chunks if c["kind"] == "exercises" and line.search(c["text"])]
            else:
                label = f"{LABEL_WORD[word.lower()]} {number}"
                matches = [c for c in chunks if c["label"] == label]
            found += [c["id"] for c in matches if c["id"] not in found]
    return found


class Retriever:
    def __init__(self, chunks_path: Path = DEFAULT_CHUNKS, chroma_dir: Path = CHROMA_DIR,
                 embed: Embed | None = None, prefix: str = QUERY_PREFIX,
                 use_keywords: bool = True, use_names: bool = True,
                 use_section_formulas: bool = True):
        chunks = load_chunks(chunks_path)
        rebuild = "Run python -m ingest.index."
        if not Path(chroma_dir).is_dir():
            raise IndexNotReady(f"No index at {chroma_dir}. {rebuild}")
        try:
            self.collection = open_client(chroma_dir).get_collection(COLLECTION, embedding_function=None)
        except Exception as exc:  # chromadb raises several unrelated types here
            raise IndexNotReady(f"Cannot open the index ({exc}). {rebuild}") from exc
        if (self.collection.metadata or {}).get("fingerprint") != fingerprint(chunks):
            raise IndexNotReady(f"The index does not match the chunks. {rebuild}")
        self.chunks = {c["id"]: c for c in chunks}
        self.piece_owner = [c["id"] for c in chunks for _ in c["pieces"]]
        self.keywords = BM25([piece for c in chunks for piece in c["pieces"]])
        self.embed = embed or embedding_function()
        self.prefix = prefix
        self.use_keywords, self.use_names = use_keywords, use_names
        self.use_section_formulas = use_section_formulas

    def section_formulas(self, chunk_ids: list[str]) -> list[str]:
        """Numbered formulas from the sections of the worked examples among `chunk_ids`,
        in book order, leaving out any already there."""
        sections = {self.chunks[i].get("section") for i in chunk_ids
                    if self.chunks[i]["kind"] == "worked_example"}
        return [i for i, c in self.chunks.items() if c.get("type") == "formula"
                and c.get("section") in sections and i not in chunk_ids]

    def _searchable(self, chunk_id: str, question: str) -> bool:
        # Exercises are questions without answers; keep them out unless one is asked about.
        return self.chunks[chunk_id]["kind"] != "exercises" or bool(EXERCISE_RE.search(question))

    def vector_ranking(self, question: str) -> list[tuple[str, float]]:
        """Every searchable chunk with its cosine similarity, best first."""
        result = self.collection.query(
            query_embeddings=self.embed([self.prefix + question]),
            n_results=len(self.piece_owner), include=["metadatas", "distances"])
        hits = [(m["chunk_id"], 1.0 - d) for m, d in zip(result["metadatas"][0], result["distances"][0])]
        return best_per_chunk([h for h in hits if self._searchable(h[0], question)])

    def keyword_ranking(self, question: str) -> list[tuple[str, float]]:
        """The chunks sharing at least one word with the question (without the prefix)."""
        hits = zip(self.piece_owner, self.keywords.scores(question))
        return best_per_chunk([(i, s) for i, s in hits if s > 0 and self._searchable(i, question)])

    def search(self, question: str, k: int = TOP_K) -> list[dict]:
        """The k best chunks, then any section formulas of worked examples among them
        (see the module notes). Each also carries "similarity" (cosine, higher is
        closer), "vector_rank", "keyword_rank" (None if no shared word), "named" and
        "added" (True for a section formula added after the k best)."""
        question = question.strip()
        if not question:
            raise ValueError("The question is empty.")
        vector = self.vector_ranking(question)
        keyword = self.keyword_ranking(question) if self.use_keywords else []
        merged = merge_rankings([i for i, _ in vector], [i for i, _ in keyword])
        named = named_chunks(question, list(self.chunks.values())) if self.use_names else []
        order = named + [i for i in merged if i not in named]
        top = order[:k]
        added = self.section_formulas(top) if self.use_section_formulas else []

        similarity = dict(vector)
        vector_rank = {i: n for n, (i, _) in enumerate(vector, 1)}
        keyword_rank = {i: n for n, (i, _) in enumerate(keyword, 1)}
        return [{**self.chunks[i], "similarity": similarity.get(i), "vector_rank": vector_rank.get(i),
                 "keyword_rank": keyword_rank.get(i), "named": i in named, "added": i in added}
                for i in top + added]
