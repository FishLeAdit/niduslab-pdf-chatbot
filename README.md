# Machine Learning Essentials chatbot

A FastAPI service that answers questions **only** from the 48-page book
*Machine_Learning_Essentials.pdf*. It reads the book's text, tables, figures and
formulas, cites the section, page, table or figure it used, does calculations in
Python, and says so when the book has no answer.

```
POST /ask   {"question": "Loan tree: income above 40k, debt ratio 0.5. Approve?"}

{"answer": "... the path leads to the leaf node “Reject”, so the loan would not be approved.",
 "sources": [{"section": "7.1 Decision Trees", "page": 33, "type": "figure", "label": "Figure 7.1.1"}]}
```

- How the pieces fit: [ARCHITECTURE.md](ARCHITECTURE.md)
- Test questions, results and mistakes: [TEST_REPORT.md](TEST_REPORT.md)
- How AI tools were used: [AI_USAGE.md](AI_USAGE.md)

## Run it

Needs Python 3.13 (the version it was built and tested on; the pinned packages were
not tried on others), and a free Groq API key from https://console.groq.com/keys.
Installing the requirements takes about 5 minutes (it includes PyTorch for the
embedding model).

```bash
git clone <this repository> && cd <its folder>
python -m venv .venv
.venv\Scripts\activate          # Windows;  source .venv/bin/activate on macOS/Linux
pip install -r requirements.txt

cp .env.example .env            # Windows: copy .env.example .env
# then put your key in .env:  GROQ_API_KEY=...
```

The book is not in the repository. Put it at **`data/Machine_Learning_Essentials.pdf`**,
then build the index (about a minute; the first run downloads the embedding model,
about 130 MB):

```bash
python -m ingest.extract        # PDF -> data/book.json and figure crops
python -m ingest.chunk          # -> data/chunks.json (uses the saved figure descriptions)
python -m ingest.index          # -> data/chroma/ (vector store)
```

Start the server and ask a question:

```bash
uvicorn app.main:app
curl -X POST http://127.0.0.1:8000/ask -H "content-type: application/json" \
     -d '{"question": "Which algorithms are slow to scale to big data?"}'
```

Or open **http://127.0.0.1:8000/** for a simple web page: ask a question and see the
answer, its sources, and the matching table (drawn as a table) or figure (the image
from the PDF) beside it. FastAPI's own test page is at http://127.0.0.1:8000/docs.
A question can also be asked from the command line: `python -m app.answer "your question"`.

Offline tests (no API key or tokens needed): `pytest` (279 tests).

### Settings (`.env`)

| Variable | Default in `.env.example` | Meaning |
|---|---|---|
| `LLM_PROVIDER` | `groq` | `groq` or `gemini` |
| `LLM_MODEL` | `openai/gpt-oss-120b` | the model at that provider (tested with this one) |
| `GROQ_API_KEY` / `GEMINI_API_KEY` | | the key for the chosen provider |

The figure descriptions were made once with Gemini and are committed
(`data/figure_descriptions.json`), so running the app needs no vision model.

## Main choices

### Tables

The book's 15 tables have only horizontal rules, so the usual table finders fail
(pdfplumber finds nothing for Table A.1.1 and mistakes a plot for a table). Tables
are rebuilt from word positions: a column break is a vertical gap no word crosses,
a line with every column filled starts a new row, and a line with gaps is a wrapped
cell ("re- / gression") joined to the row above. Spanning headers such as
"Predicted" and the rotated "Actual" are attached to the cells they cover.

Each table is one chunk, written one row per line as `column = value`, with its
number, caption, section and page. A table is never split, and the LLM is told to
read a value from its row and column. Every table was checked by eye against the PDF.

### Figures

The figures are vector drawings, not images, so each one is cropped by rendering
the page area above its caption to PNG. A vision model (`gemini-3-flash-preview`)
described each crop with every label, value, arrow and branch, not just a summary;
for the loan tree, each root-to-leaf path is written out. All 18 descriptions were
checked against the images: 6 had errors (for example, Figure 5.5.1's gap between
training and validation loss "narrows" when it widens) and were corrected by hand.
The description and caption form the figure's chunk, so a figure is found by
search and read by the LLM like any other text.

### Maths

The LLM never does arithmetic. It picks the book's formula (a numbered equation,
a fitted model such as the house-price example, or a worked example's steps) and
writes it as an expression with named values. Python then:

1. checks every number is in the question or in a cited chunk, so a guessed value
   is refused. A value describing the user's case (a house's area) must come from
   the question; if it is missing, the user is asked for it instead of given a guess;
2. evaluates the expression with a small parser built on Python's `ast`, which allows
   only numbers, the named values, + − × / powers, brackets and `exp`, `log`,
   `sqrt`, `abs`. Nothing is passed to `eval()`;
3. writes the working: formula, each value and where it came from, the
   substitution and the result.

Mr. X's house: `40 + 2.1 × 70 − 1.5 × 5 = 179.5` thousand dollars.

### Chunks

One concept per chunk, following the book's own structure: a definition, a
paragraph with a bold term, a table, a figure, a formula with the text that
introduces it, a worked example. No fixed length and no overlap, because nothing
is cut. This gives 268 chunks, median 64 tokens. Small chunks match a question
sharply and point to one place in the book; because they are small, 15 can be sent
to the LLM. The cost: less context per chunk. Full reasoning: `notes/chunk-size.md`.

### Search

Two searches, merged by rank: embeddings (`BAAI/bge-small-en-v1.5`, local, stored
in ChromaDB) for meaning, and keyword search (BM25) for exact terms and symbols.
Keyword search was added after embeddings alone missed several exact terms (top 8:
25 to 30 of 32 test questions). A table, figure or equation named by number is
fetched directly. A worked example also brings its section's formula, so the
medical-test example arrives with Bayes' theorem.

### Answering and refusing

The LLM (Groq, `openai/gpt-oss-120b`, temperature 0) sees the chunks under ids and
must reply in a fixed JSON shape: status (`answered`, `false_premise`,
`not_in_book`), the answer, and the ids of the chunks it used. Code builds `sources`
from those chunks' metadata, so the LLM cannot invent a page or label. A refusal
always gives one fixed sentence and `sources: []`, so no general knowledge can slip
out with it. Nearby topics are not answers: SMOTE, AdaBoost or elastic net are
refused even though the book covers imbalanced data, boosting and regularisation.

## What does not work well

- **Invented links.** The LLM sometimes joins two facts with "because" when the book
  only lists them side by side (tanh is "centred on zero" and "common in recurrent
  nets"). A prompt rule against it did not help. Nothing in code can check the
  wording of a sentence.
- **Incomplete corrections.** A false premise is corrected, but the other half of the
  book's answer can be left out ("ridge does not set weights to zero", without
  "only lasso does").
- **Reworded questions with no shared words.** Search can miss them: "why might a
  model get worse months after launch?" ranks the data drift chunk 19th. Keyword
  search does not match plurals ("parameter" vs "parameters").
- **The number check matches values, not meanings.** A number in a cited chunk is
  accepted even if it means something else. Inputs are traced only if the LLM labels
  them as inputs. Details: `notes/known-limitations-calc.md`.
- **Figures are only as good as their descriptions.** A fact the description missed
  cannot be found.
- **Free-tier limits.** Groq allows 8,000 tokens a minute and 200,000 a day. A
  question uses about 4,000, so about two questions a minute and 50 a day. Short
  waits are retried; the daily limit gives HTTP 429 with a wait time. When many large
  figure chunks match, the lowest-ranked chunks are left out to stay under the limit.
- **Answers vary slightly between runs**, even at temperature 0: same facts and
  sources, different wording.
- One question at a time: no chat history.

## Repository

| Folder | Contents |
|---|---|
| `app/` | API (`main.py`), search, answering, calculations, the LLM provider, the web page (`web.py`, `static/`) |
| `ingest/` | extraction, figure descriptions, chunking, indexing |
| `tests/` | unit tests, the 31-question test set and its runner |
| `notes/` | design notes, test runs (`notes/test-runs/`) and the AI log |
| `data/` | the saved figure descriptions; generated files and the book go here |
