"""Stage 3: embed every search piece and store the vectors in ChromaDB.

Run:  python -m ingest.index      (after python -m ingest.chunk)

Output: data/chroma/  (rebuilt from scratch each time)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from app.retrieval import (CHROMA_DIR, COLLECTION, DEFAULT_CHUNKS, Embed, IndexNotReady,
                           embedding_function, fingerprint, load_chunks, open_client)


def build_index(chunks: list[dict], chroma_dir: Path, embed: Embed) -> int:
    """Replace the index with one vector per search piece. Returns the number of vectors."""
    ids, texts, metadatas = [], [], []
    for chunk in chunks:
        for n, piece in enumerate(chunk["pieces"]):
            ids.append(f"{chunk['id']}-{n}")
            texts.append(piece)  # no query prefix here: it is for questions only
            metadatas.append({"chunk_id": chunk["id"], "kind": chunk["kind"]})

    client = open_client(chroma_dir)
    if any(c.name == COLLECTION for c in client.list_collections()):
        client.delete_collection(COLLECTION)
    collection = client.create_collection(
        COLLECTION, configuration={"hnsw": {"space": "cosine"}},
        metadata={"fingerprint": fingerprint(chunks)}, embedding_function=None)
    collection.add(ids=ids, embeddings=embed(texts), metadatas=metadatas)
    return len(ids)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Embed the chunks into the vector store.")
    ap.add_argument("--chunks", type=Path, default=DEFAULT_CHUNKS)
    ap.add_argument("--out", type=Path, default=CHROMA_DIR)
    args = ap.parse_args(argv)

    try:
        chunks = load_chunks(args.chunks)
        count = build_index(chunks, args.out, embedding_function())
    except (IndexNotReady, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Indexed {count} vectors for {len(chunks)} chunks in {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
