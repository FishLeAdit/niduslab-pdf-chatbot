# AI log

## Stage 0: Setup (Tuesday night)

- Claude chat read the task, inspected the book, and drafted `CLAUDE.md` and `to-do.md`.
- Claude Code (Haiku 5.5) set up the project skeleton: `git init`, `.venv` on Python 3.13, folders `app/`, `ingest/`, `tests/`, `notes/`, `.gitignore`, `.env.example`, and a pinned `requirements.txt` (full `pip freeze`, 120 lines).
- Not yet done by the owner: LLM API key, and the decision on whether to commit the book (default: no).

## Extra: model check script (after Stage 0)

- Owner said Google AI Studio does not let them choose a model. The pricing page does not say which model a key gets for free.
- Claude Code wrote `app/check_models.py`. It lists the Gemini models the key can call and sends each a one-word test. It reads the key from `.env` and does not print it.
- Mistake: Claude Code ran the script before checking whether a key existed. A key was already in `.env`, so it made about 25 real test requests. Found when the output showed live results. Next time, check for the key first.
- Result of one run: `gemini-3-flash-preview` answered OK. Several 2.5 models return 404 "no longer available to new users". Image and TTS models return 429 quota errors. `gemini-3.1-flash-lite` returned 503 (high demand). The run covered only 15 of the Gemini models.
- Not yet chosen: the model name for `LLM_MODEL`. Owner to decide.

## Stage 1: Extraction (Tuesday night, Claude Code, Opus 5.5)

What Claude Code wrote:
- `ingest/layout.py`: reads each page into words and lines with font size and boldness; marks superscripts as `^` (`e^(−z)`, `m^2`); drops running headers and page numbers by position; finds black rules and the coloured box frames.
- `ingest/tables.py`: rebuilds tables from word positions (caption above, booktabs rules; columns from x-gaps; a line with every column filled starts a new row, otherwise it is a wrapped continuation). Spanning labels ("Predicted", rotated "Actual") are prefixed to the cells they cover.
- `ingest/figures.py`: crops each figure as the strip between its caption and the body text above, rendered to PNG at 200 dpi.
- `ingest/formulas.py`: rebuilds the four numbered display formulas into one line, using the fraction bar position.
- `ingest/text_utils.py`: joins lines and undoes line-end hyphens using the book's own vocabulary.
- `ingest/extract.py`: walks the pages in reading order, tracks the section, and writes `data/book.json` (283 blocks), `data/figures/*.png` (18) and `data/extraction_review.md`.
- `tests/test_extraction.py` (18 tests, all pass) and `pytest.ini`.

Ideas rejected by the owner: none this stage.

Mistakes Claude Code made, and how they were found:
- A throwaway exploration script called `get_drawings()` inside its own loop (quadratic). It hit the 2-minute timeout; fixed by calling it once per page.
- The first text dump crashed on the Unicode minus `−` because the Windows console uses cp1252. Found from the traceback; afterwards output went to UTF-8 files.
- The first hyphen-joining rule produced "twodimensional", "seventyfive" and, after a first fix, "inter-actions". Found by reading the review file and then logging every join decision (37 in the book). Two fixed; "seventyfive" (Figure 6.1.1 caption) is still wrong, because "seventy" appears nowhere else in the book.
- The "bold term starts a new paragraph" rule split the title page into tiny blocks, and the Further Reading bullets became six separate blocks. Found by reading the block list; fixed (rule now applies to body-size text only, and bullets count as list items).

Owner's own work this stage:
- Checked every table and figure crop against the PDF using `data/extraction_review.md`; found no problems.
- Decided formula blocks keep the label "Equation N.N.N" rather than an empty label.
- Wrote or changed no code this stage.
