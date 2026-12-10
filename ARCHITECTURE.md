# Architecture

Two paths: one runs once to turn the PDF into a searchable index (`ingest/`), the
other runs for every question (`app/`).

## 1. PDF to chunks (run once)

```
Machine_Learning_Essentials.pdf
        │
        ▼
 ingest/extract.py ── layout.py    characters, fonts, lines and boxes per page (PyMuPDF);
        │                          running headers and page numbers dropped
        ├── tables.py              tables rebuilt from word positions (no cell borders in this book):
        │                          columns from gaps, wrapped cells merged, one row per line
        ├── figures.py             each figure is a vector drawing: the area above its caption
        │                          is rendered to PNG (data/figures/)
        ├── formulas.py            numbered formulas rebuilt as one line: 1 / (1 + e^(−z))
        ▼
 data/book.json                    blocks in reading order, each with section, PDF page(s) and label
        │
        ▼
 ingest/describe_figures.py        a vision model (Gemini) describes each PNG: labels, values,
        │                          arrows, every branch of the tree. Saved and committed in
        │                          data/figure_descriptions.json, so the app needs no vision model
        ▼
 ingest/chunk.py                   one concept per chunk, following the book's structure:
        │                          a definition, a paragraph, a table, a figure (caption +
        │                          description), a formula with its text, a worked example.
        │                          Nothing is ever split. 268 chunks, median 64 tokens.
        ▼
 data/chunks.json                  text + metadata: section, page(s), type, label
        │
        ▼
 ingest/index.py                   embeds each chunk with BAAI/bge-small-en-v1.5 (local)
        ▼
 data/chroma/                      ChromaDB vector store
```

## 2. Question to answer (every request)

```
POST /ask {"question": ...}
        │
        ▼
 app/main.py         checks the input (text, not empty, at most 1,000 characters)
        │
        ▼
 app/retrieval.py    two searches over the chunks, merged by rank:
        │              embeddings (meaning) + BM25 keywords (exact words, symbols)
        │            a table/figure/equation named by number goes first;
        │            a worked example brings its section's formula
        ▼
 app/answer.py       the 15 best chunks (fewer if they pass 16,000 characters)
        │            go into a prompt with fixed rules: use only these excerpts,
        │            say "not in the book", correct a false premise
        ▼
 app/llm.py          Groq, openai/gpt-oss-120b, temperature 0, strict JSON schema
        │            reply: status, answer, ids of the chunks used, calculation plan
        ▼
 app/answer.py       • not in the book → fixed message, sources = []
        │            • sources built by code from the cited chunks' metadata,
        │              so the LLM cannot invent a page or label
        │            • calculation → app/calc.py
        ▼
 app/calc.py         the LLM only picks the formula and the values. Python checks that
        │            every number is in the question or a cited chunk (inputs must come
        │            from the question), evaluates with a small ast-based parser (no eval),
        │            and writes formula, values, substitution and result
        ▼
 {"answer": ..., "sources": [{"section", "page", "type", "label"}]}
```

## The web page (bonus)

`GET /` serves one HTML page (`app/static/index.html`) that calls `POST /ask` like any
other client. For each table or figure in the sources it calls `GET /item?label=...`
(`app/web.py`), which looks the label up in the chunks and returns the table's rows and
columns, or the figure's caption and the link to its PNG crop (`GET /figures/...`,
served from `data/figures/`). `POST /ask` itself is unchanged.

## Failure handling

| Problem | Reply |
|---|---|
| Empty, missing, non-text or too-long question | 422 with a sentence saying what is wrong |
| Groq rate limit | waits and retries short waits; otherwise 429 with Retry-After |
| LLM error or malformed reply | 502 |
| Prompt too large for the provider | 502, asking for a narrower question |
| Chunks or index missing or unreadable | 503; the server still starts so it can say why |

## Where to look

| Folder | What |
|---|---|
| `ingest/` | extraction, figure descriptions, chunking, indexing |
| `app/` | API, search, answering, calculations, the LLM provider, the web page |
| `tests/` | offline unit tests (`pytest`), the 31-question test set and its runner |
| `notes/` | design notes, test runs and the AI log |
