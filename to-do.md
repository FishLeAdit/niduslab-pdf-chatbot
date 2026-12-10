# To-do: NidusLab PDF chatbot

**Deadline: 11 December 2026 (Friday). Aim to submit Thursday night.**

## Which model when

| Command | Model | Use it for |
|---|---|---|
| `/model haiku` | Haiku 5.5 | Small, mechanical jobs |
| `/model sonnet` | Sonnet 5.5 | Most of the coding |
| `/model opus` | Opus 5.5 | Hard design and debugging |
| `/model opusplan` | Opus in plan mode, then Sonnet | Stages where the design matters |

- In VS Code you can also click the model name under the prompt box. Type `/plan` for plan mode.
- Switch at the start of a stage and `/clear` first. Progress is kept in this file.
- Effort defaults to medium. Try `/effort high` for stages 1 and 7.
- Fable 5.2 isn't needed here and may bill to usage credits.
- If you hit an Opus limit, carry on with Sonnet.

## First prompt to paste

> Read CLAUDE.md, to-do.md and docs/task.pdf. Do Stage 0 only. Explain your choices briefly, then stop.

---

## Tuesday night

### Stage 0: Setup
**Model: Haiku 5.5** (boilerplate)

- [x] `git init`, virtual environment, `requirements.txt` with pinned versions
- [x] Folders: `app/`, `ingest/`, `tests/`, `data/`, `docs/`, `notes/`
- [x] `.gitignore` (`.env`, `.venv`, the two PDFs, vector store) and `.env.example`
- [x] Start `notes/ai-log.md`. First entry: Claude chat read the task, inspected the book and drafted `CLAUDE.md` and `to-do.md`
- [x] **Me:** get a free LLM API key and put it in `.env`
- [x] **Me:** decide whether to commit the book (default: no, and the README says where to put it)

### Stage 1: Extraction (the most important stage)
**Model: opusplan, high effort** (unusual table layout, vector figures)

- [x] Text per page with section headings, headers and footers removed
- [x] All 15 tables, rows and columns intact, with number, caption, section, page
- [x] All 18 figures cropped to PNG, with number, caption, section, page
- [x] Formulas, definitions and worked examples kept whole
- [x] Save as readable JSON; test that counts and pages match the inventory in `CLAUDE.md`
- [x] **Me:** compare every table and crop with the PDF by eye

## Wednesday

### Stage 2: Figure descriptions
**Model: Sonnet 5.5** for the script, **Opus 5.5** to check descriptions against the images

- [x] Script sends each crop to a vision model and saves the description with its caption
- [x] Include labels, values, arrows and relationships, not only a summary
- [x] **Me:** check all 18. For Figure 7.1.1, follow every branch to its leaf
- [x] Commit the saved descriptions and note which model made them

### Stage 3: Chunking and search
**Model: Sonnet 5.5**

- [x] Chunk by section; each table, figure, formula and worked example stays whole
- [x] Metadata on every chunk: section, page, type, label
- [x] Embed and store in ChromaDB
- [x] Small retrieval check: is the right chunk in the top results?
- [x] If exact terms are missed, add keyword search (BM25) alongside embeddings
- [x] **Me:** write down why I chose this chunk size

### Stage 4: Answering and refusing
**Model: opusplan** (grounding rules are subtle)

- [x] Prompt that answers only from the retrieved chunks
- [x] Structured output: answer, used chunk IDs, found or not found
- [x] Formula chunks return `label: ""` in `sources` (the equation number stays inside the chunk)
- [x] Not in the book gives a clear message and `sources: []`
- [x] False premise gets corrected from the book, with sources
- [x] Refusal tests: use the SMOTE and ARIMA questions from `tests/retrieval_questions.json`, because the book discusses nearby topics (imbalanced data, time series)
- [x] Send 15 chunks to the LLM
- [x] When a used chunk crosses a page break, return one `sources` entry for each page (formula chunks keep the formula's page)
- [x] Use questions 9, 10 and 11 in `tests/owner_questions.json` as false-premise (9) and refusal (10, 11) tests
- [x] Groq added as a second LLM provider (Gemini free tier allows only 20 requests a day)
- [x] **Me:** set `LLM_MODEL=openai/gpt-oss-120b` in `.env`

### Stage 5: Calculations
**Model: opusplan**

- [x] LLM picks the formula and values from the chunks; Python computes
- [x] Calculations must also work from worked-example chunks (type "text"), such as the house-price model, not only formula chunks
- [x] Safe `ast`-based evaluator (including what the sigmoid needs)
- [x] Answer shows formula, substitution and result
- [x] Missing input values produce a clear message, not a guess
- [x] Every number the LLM supplies must appear in the question or a cited chunk
- [x] Numbers typed into the formula are traced too (only 0, 1, and 2 as a power, are exempt)
- [x] **Me:** decided on the medical-test gap: a worked example now brings its section's numbered formulas
- [x] LLM temperature 0 (Groq only; Gemini 3 stays at its default, as Google advises)
- [x] Borrowed example values: inputs must come from the question unless it names the book's example (commit `cd6f311`; live check below)
- [x] Live check of the input rule: the medical test failed once; one sentence added to rule 7 fixed it, so `cd6f311` stays
- [x] House-price questions, the rest of the calculation set and all 8 Stage 4 questions rerun: all pass (`notes/stage5-reruns/README.md`)
- [x] Budget: Groq allows 200,000 tokens a day and refills about 139 a minute; one question uses about 4,100
- [x] Owner's own work this stage: added to `notes/ai-log.md`

### Stage 6: API
**Model: Sonnet 5.5**

- [x] `POST /ask` in the exact format
- [x] Handle empty or oversized question, LLM error or rate limit, unreadable file
- [x] Groq rate limit: wait and retry when the wait is short, then return a clear error (not a crash, not a "not in the book" answer). `app/llm.py` already retries per-minute limits and gives up at once on waits over 60 s; the API must turn that into a clear message and HTTP status
- [x] Note for README: Groq's free `gpt-oss-120b` allows 200,000 tokens a day (not shown in the rate-limit headers). One question uses about 4,000, so roughly 50 questions a day. Seen on 9 December, when a check run hit it (in `notes/api-facts.md`)
- [x] Test with 10 questions in a row and record what happens (10 of 10, `notes/api-check-stage6.txt`)
- [x] API tests with the LLM mocked
- [x] Owner's own work this stage: add to `notes/ai-log.md`

## Thursday

### Stage 7: Testing and fixing
**Model: Opus 5.5, high effort** to find and diagnose failures; **Sonnet 5.5** for the test runner

- [x] At least 20 questions with correct answers, at least 4 each: text, tables, figures, calculations, not in the book
- [x] Add some false-premise and reworded questions
- [x] **Me:** verify every expected answer in the PDF
- [x] Finish run 1: 26 of 31 pass the automatic checks (`notes/test-runs/run1.md`)
- [x] Run Mr. X's four questions (page 1 of the task): table, figure, calculation right; ridge right but does not mention lasso
- [x] Script that records answers, sources and pass or fail (`tests/run_test_set.py`)
- [x] Record at least 3 real mistakes and why each happened (note them before fixing): 4, in `notes/test-runs/mistakes.md`
- [x] **Me:** decide which mistakes to fix (all three), and whether premise-1 and premise-2 count as mistakes (partly correct)
- [x] Fix, then rerun only the failed questions: 3 of 4 mistakes fixed in run 2 (`notes/test-runs/run2.md`, `fixcheck1.md`); the "because" link (table-4) is not

### Stage 8: Documents
**Model: Sonnet 5.5**

- [x] `ARCHITECTURE.md`: PDF to chunks, question to answer
- [x] `README.md` (drafted by Claude Code at the owner's request; **Me:** read it)
- [x] `TEST_REPORT.md` (Structure drafted by Claude Code at the owner's request; **Me:** read it, edited it where corrections needed to be made)
- [x] `AI_USAGE.md` (structure drafted by Claude Code from the log; **Me:** check every claim is true for me, edited it wherever necessary)

### Stage 9: Final check and submit
**Model: Sonnet 5.5**

- [x] Fresh clone, follow only the README, confirm it runs (10 December, Python 3.13)
- [x] No keys in any file or in git history (checked 10 December). Also: Groq's organisation id is in git history (`notes/stage5-reruns/answer-run2.txt`, since `264d954`); decide whether to rewrite history before the first push
- [ ] **Me:** record a 3 to 5 minute video: run it, explain choices, show one table, one figure, one calculation question
- [ ] **Me:** make the repo public; open both links in a private window
- [ ] **Me:** email info@nidusjob.com, subject `AI_Intern_Assessment_Jawad Adit Chowdhury`, with both links

---

## Bonus, only if everything above passes
**Model: Sonnet 5.5**

- [ ] Docker
- [x] Simple web page that shows the matching table or figure beside the answer (`app/web.py`, `app/static/index.html`)
