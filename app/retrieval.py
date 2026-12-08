"""Find the chunks of the book that best match a question.

An *embedding* is a list of numbers (384 here) that stands for the meaning of
a text; texts about the same thing get vectors pointing the same way. The
index (built by ``python -m ingest.index``) holds one vector per search piece.
A question is embedded the same way and compared by cosine similarity.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Callable

import chromadb
from chromadb.config import Settings

from ingest.chunk import DEFAULT_OUT as DEFAULT_CHUNKS
from ingest.chunk import EMBED_MODEL, ROOT

CHROMA_DIR = ROOT / "data" / "chroma"
COLLECTION = "book"
TOP_K = 8
# Put in front of questions only, never in front of chunks (see the BGE model card).
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
EXERCISE_RE = re.compile(r"\bexercises?\b", re.IGNORECASE)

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


class Retriever:
    def __init__(self, chunks_path: Path = DEFAULT_CHUNKS, chroma_dir: Path = CHROMA_DIR,
                 embed: Embed | None = None, prefix: str = QUERY_PREFIX):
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
        self.extra_pieces = sum(len(c["pieces"]) - 1 for c in chunks)
        self.embed = embed or embedding_function()
        self.prefix = prefix

    def search(self, question: str, k: int = TOP_K) -> list[dict]:
        """The k best chunks, each with a "score" (cosine similarity, higher is closer)."""
        question = question.strip()
        if not question:
            raise ValueError("The question is empty.")
        # Exercises are questions without answers; keep them out unless one is asked about.
        where = None if EXERCISE_RE.search(question) else {"kind": {"$ne": "exercises"}}
        result = self.collection.query(
            query_embeddings=self.embed([self.prefix + question]),
            # Ask for enough pieces that k different chunks remain after merging.
            n_results=k + self.extra_pieces, where=where, include=["metadatas", "distances"])
        hits = [(m["chunk_id"], 1.0 - d) for m, d in zip(result["metadatas"][0], result["distances"][0])]
        return [{**self.chunks[i], "score": score} for i, score in best_per_chunk(hits)[:k]]
