# PDF chatbot: NidusLab AI Software Engineer Intern task

A chatbot that answers questions **only** from `data/Machine_Learning_Essentials.pdf` (48 pages), built with Python and FastAPI. Full brief: `docs/task.pdf`. Plan and progress: `to-do.md`.

**Deadline: 11 December 2026.**

## How to work with me

- Do one stage of `to-do.md` at a time. Tick boxes as they are done, then stop so I can review.
- I must be able to explain every part. For each design choice, tell me what, why and the main alternative, in plain words. Assume I know Python and ML basics, but explain RAG-specific ideas.
- Keep it simple. A small tool that works beats a big one that breaks. No bonus features until the core passes its tests.
- Never say something works without running it. Show me the output.
- Never hardcode answers, test questions or book facts into the app. NidusLab will ask their own questions.
- `README.md` and `TEST_REPORT.md` must be in my own words. You may give me outlines, facts and result tables.
- After each stage, add to `notes/ai-log.md`: what you wrote, ideas I rejected, and mistakes you made and how they were found. Record only real events. Ask me what I wrote or changed myself.

## Required behaviour

1. Extract text, tables, figures and formulas. Keep table rows and columns together. Link each table and figure to its number, caption, section and page.
2. Turn each figure into searchable text, stored with its caption. Saved descriptions are committed so the app runs without a vision model.
3. Chunk without splitting a table, formula or worked example. The chunk size needs a stated reason.
4. Embed the chunks into a vector store and retrieve the best ones.
5. Answer with an LLM using only the retrieved chunks, and show the sources used.
6. Calculations use the book's formula or model, show the working, and do the arithmetic in Python.
7. If the book has no answer, say so and return an empty `sources` list. No general knowledge, no guessing. If a question assumes something false, say what the book really says.
8. FastAPI with input checks. Handle an empty question, an LLM error and an unreadable file.

## API contract (exact format)

`POST /ask`

Request:

```json
{"question": "your question here"}
```

Response:

```json
{"answer": "text",
 "sources": [{"section": "7.1 Decision Trees", "page": 33,
              "type": "figure", "label": "Figure 7.1.1"}]}
```

- `page`: PDF page, 1 to 48 (not the printed number)
- `type`: `text`, `table`, `figure` or `formula`
- `label`: table or figure number, or `""`

The LLM returns the IDs of the chunks it used. Code builds `sources` from chunk metadata, so the LLM cannot invent a page or label.

## Default stack (change only with a reason)

- Python 3.11+, FastAPI, Pydantic, Uvicorn
- PyMuPDF for text and page rendering; pdfplumber if needed for word positions
- `sentence-transformers` (for example `BAAI/bge-small-en-v1.5`), local
- ChromaDB
- Runtime LLM: a free tier (Gemini or Groq). Check current model names and limits in the provider's docs. Keep the provider behind one small module.

Suggested layout: `app/` (API, retrieval, answering, maths), `ingest/` (extraction, figures, chunking, indexing), `tests/`, `data/`, `notes/`.

## Facts about this PDF (checked)

- LaTeX-generated, with **no embedded images**. Figures are vector drawings: render the page region to PNG.
- Printed page N is PDF page N + 4 in the main body. Always use the 1-based PDF page index.
- Table captions sit **above** tables. Figure captions sit **below** figures.
- Tables have horizontal rules only. pdfplumber's default `extract_tables()` fails: nothing for Table A.1.1, and plot text mistaken for a table on page 18.
- Table cells wrap and hyphenate across lines ("re- / gression"). Merge them.
- The minus sign in formulas is often Unicode `−` (U+2212). Normalise it before computing.
- Strip running headers and page numbers. A section can continue across pages, so carry its heading forward.
- Chapters end with Exercises (questions without answers). Tag them so they don't crowd out real content in search.
- Text extraction keeps a figure's words but loses its structure, such as which branch of a tree is "yes".

## Inventory (use only to test extraction)

15 tables, as label (PDF page): 1.2.1 (6), 1.3.1 (7), 2.3.1 (13), 3.5.1 (18), 4.4.1 (22), 5.3.1 (25), 5.3.2 (26), 5.5.1 (28), 6.1.1 (30), 6.2.1 (31), 7.2.1 (35), 7.3.1 (36), 8.2.1 (40), 9.3.1 (46), A.1.1 (47)

18 figures: 1.5.1 (8), 2.2.1 (12), 2.3.1 (13), 3.2.1 (16), 3.3.1 (17), 3.4.1 (18), 4.1.1 (21), 5.2.1 (25), 5.3.1 (27), 5.5.1 (27), 6.1.1 (29), 7.1.1 (33), 7.1.2 (34), 7.3.1 (36), 8.1.1 (39), 8.2.1 (39), 9.1.1 (43), 9.3.1 (45)

## Safety and repo rules

- API keys live in environment variables. `.env` is gitignored; `.env.example` is committed.
- Never `eval()` LLM output. Evaluate arithmetic with a small `ast`-based parser that allows only listed operators and functions.
- The repo must be **public** at submission. The task PDF says private, but NidusLab corrected that by email.
- Don't commit the book or task PDF unless I say so.

## Deliverables

Code that runs, `README.md` (how to run; choices for tables, figures and maths; what doesn't work well), `ARCHITECTURE.md`, `TEST_REPORT.md`, `AI_USAGE.md`, `.env.example`, and a 3 to 5 minute demo video.
