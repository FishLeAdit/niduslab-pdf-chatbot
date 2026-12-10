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

## Stage 2: Figure descriptions, script (Claude Code, Sonnet 5.5)

What Claude Code wrote:
- `app/llm.py`: the only module that calls the LLM provider (Gemini over REST with `httpx`); retries rate limits and server errors; rejects cut-off or empty answers.
- `ingest/describe_figures.py`: sends each crop with its caption and the figure's extracted words to the model; saves after each figure; never overwrites a saved description without `--only` or `--force`; writes `data/figure_review.md`.
- `tests/test_describe_figures.py` (6 tests, fake model). All 24 tests pass.
- `.gitignore`: `data/figure_descriptions.json` is committed; the review file is not.
- Ran it: 18 of 18 figures described by `gemini-3-flash-preview` (one HTTP 503, succeeded on retry). Claude Code compared only Figure 7.1.1 with its crop; all four paths matched.
- Not yet done: checking all 18 against the images.

Mistakes Claude Code made, and how they were found:
- A patch script turned `\n` inside a string into a real line break, leaving `describe_figures.py` with a syntax error. Found at once when the script and tests failed to run; fixed.

## Stage 2: Figure descriptions, check (Wednesday, Claude Code, Opus 5.5)

What Claude Code did:
- Viewed all 18 crops and compared each with its `gemini-3-flash-preview` description. Listed the errors first; the owner agreed to fixing them by hand rather than rerunning the model (a rerun could add new mistakes).
- 12 descriptions were correct. Errors found in the model's descriptions, all corrected by hand in `data/figure_descriptions.json`:
  - Figure 5.5.1: said the gap between training and validation loss "narrows" before early stopping. It stays about 0.1, then widens. The most serious one, since it reverses the figure's point.
  - Figure 3.3.1 (degree 12): said the curve passes "directly through almost every" point (it misses the highest one), and left out that it drops off the bottom of the plot twice. Degree 3 minimum added.
  - Figure 9.3.1: individual bars near zero by about component 20, not 30; cumulative line reaches 1.0 by about 45 to 50, not 64.
  - Figure 4.1.1: blue group centre about x1 = −1.3, not −2.
  - Figure 5.3.1: said orange is above blue "across the entire range"; they overlap at 1.0 from FPR about 0.82.
  - Figure 6.1.1: added that at k = 75 several red points at the tip of the red crescent fall in the blue region (what "oversmooth" means).
- Fixed the "seventyfive" caption at its source: `ingest/text_utils.py` now always keeps the hyphen in number words twenty-one to ninety-nine (an English rule, not a book fact). Added `tests/test_text_utils.py` (3 tests). Reran extraction: only that caption changed in `book.json`, and all 18 crops are byte-identical, so the saved image hashes still match. 27 of 27 tests pass.
- The `model` field still says `gemini-3-flash-preview`; the corrections are recorded here.

Mistakes Claude Code made, and how they were found:
- The first `book.json` diff command crashed on the Unicode minus `−` (Windows console cp1252 again, the same as in Stage 1). Found from the traceback; rerun with UTF-8 output.

Owner's own work this stage:
- Chose to correct the descriptions by hand instead of rerunning the vision model.
- Reviewed the corrected descriptions against the crops in `data/figure_review.md`; found no further problems.
- Asked why generated data (`book.json`, crops) is gitignored when the task does not forbid it. Decided to keep it ignored: it is rebuilt by one command, and in a public repo it would publish the book's full text and figures.

## Stage 3: Chunking (Wednesday, 9 December, Claude Code, Sonnet 5.5)

Plan:
- Claude Code measured the blocks and proposed a chunking plan before writing code (one concept per chunk, search top 8). The owner approved it with nine changes.

Where the nine changes came from:
- The owner got them from a separate Claude chat that had not seen the code or `book.json`, and asked Claude Code to object to any that were wrong. None was rejected.
- Accepted and done: (1) table rows written with column names; (2) Contents pages kept out, front matter sections stated; (5) page check on chunks that cross a page break; (6) report of figure words missing from descriptions; (8) coverage tests; (9) this record.
- Accepted, to be done with the index: (3) compare retrieval with and without the query prefix; (4) merge hits from one figure's pieces before taking the top 8 (the 512-token test is done); (7) retrieval check with reworded, calculation and not-in-book questions.
- Adjusted: (1) the "row name: column = value" form would mislead for Table 1.2.1 (first column is a number) and Table 5.5.1 (it repeats), so those write every cell as column = value. (2) The Contents pages were already left out by the Stage 1 extractor, so only a test was added.

What Claude Code wrote:
- `ingest/chunk.py`: blocks to chunks (268: 231 text, 15 table, 18 figure, 4 formula) and search pieces (274, six figures in two pieces, largest 510 tokens). Writes `data/chunks.json`.
- `ingest/check_figure_words.py`: reported only Greek letters (written as "mu", "sigma", "rho" in the description) and axis tick numbers covered by a stated range. No descriptions changed.
- `ingest/layout.py`: smaller word-gap limit for display-size text, fixing "MachineLearning". Only that one block changed; figure crops are byte-identical.
- Tests: `tests/test_chunk.py`, `tests/test_layout.py`, and two in `tests/test_extraction.py` that compare section names with the Contents pages (all match). 51 tests pass after the review changes below.

Mistakes Claude Code made, and how they were found:
- Stage 1 extracted the cover title as "MachineLearning". Neither the Stage 1 tests nor the review file covered it; found while reading the block list for the Stage 3 plan.
- The first table-row format dropped the first column's heading ("Paradigm", "Algorithm", "Kernel"). Found by `test_no_text_is_lost`; fixed with a "Row names:" line.

Owner's decisions:
- Formula chunks keep the equation number, but `sources` returns an empty label.
- Fix the cause of the title bug, not the one string.
- Review four finished chunks before embeddings and the index are built.

Stage 3, review of the chunks (before indexing):
- The owner approved the four sample chunks and asked to see both stacked-fraction formulas. Numerator, denominator and the exponent −z matched the page images.
- Mistake by Claude Code: the two formulas inside boxes carried their number twice, "(Equation 2.2.1) (2.2.1)". The made-up test box did not contain the printed number that real boxes have, so it passed. Found when printing the Bayes chunk at the owner's request; fixed and tested on the book.
- Owner's change: chapter summaries now take the chapter heading as their section, not the chapter's last section (9 blocks).
- Checked every PDF line against the chunks. Left out: the Contents pages, running headers, page numbers, raw words inside figures (replaced by descriptions) and the appendix title, which heads no text.
- Owner's own work this stage: wrote and changed nothing.

## Stage 3: Index and retrieval check (Wednesday, 9 December, Claude Code, Sonnet 5.5)

What Claude Code wrote:
- `ingest/index.py` and `app/retrieval.py`: local `bge-small-en-v1.5` vectors in ChromaDB (274 vectors, 268 chunks), query prefix on questions only, hits on one chunk's pieces merged before taking the top 8, exercises searched only when asked for, a clear error for a missing or out-of-date index.
- `tests/test_retrieval.py` (8 tests; 59 in total pass), `tests/retrieval_check.py` and `tests/retrieval_questions.json` (40 questions, written by Claude Code, separate from the Stage 7 set).

Results (32 answerable questions):
- Right chunk in the top 8: 25 with and 25 without the prefix. Top 1: 19 with, 17 without. Too small a difference to prove much.
- ChromaDB's top 8 equalled exact search on all 40 questions.
- Misses: overfitting, Laplace smoothing and the elbow method (all reworded), Table 7.3.1, Equations 2.3.1 and 3.1.1, and an exercise asked for by number.
- A throwaway experiment fusing keyword (BM25) ranking with the embeddings put 30 of 32 in the top 8. Not added to the app; owner to decide.
- Similarity scores overlap between book and non-book questions (22 of 32 answerable score no higher than the best non-book one), so a score threshold cannot be used to refuse.

## Stage 3: Keyword search added (Wednesday, 9 December, Claude Code, Sonnet 5.5)

The owner approved adding BM25, with instructions on merging, the tokeniser, fetching by number and what to report. The embeddings-only version was committed first as a baseline (`notes/retrieval-baseline.md`).

What Claude Code wrote:
- `app/bm25.py`: tokeniser (keeps single letters and digits, drops accents, British to American spelling) and BM25 with Lucene's defaults (k1 = 1.2, b = 0.75). No new library.
- `app/retrieval.py`: reciprocal rank fusion (constant 60, equal weight); the exercise rule and piece merging on both searches; a table, figure, equation or exercise named by number goes first.
- `tests/test_hybrid.py`; `tests/retrieval_check.py` now compares three versions, shows top 15 and token counts, and takes `--questions`. 95 tests pass.

Results, same 40 questions, no settings tuned to them (`notes/retrieval-hybrid.md`):
- Top 8: 25 to 30 of 32. Top 15: 28 to 32. Top 1: 19 to 21.
- Still outside the top 8: the reworded overfitting question (rank 12) and the gradient step formula (rank 14). One got worse: "methods struggle on large data" went from rank 1 to 5.
- Formula chunking left unchanged, as the owner asked.

Mistakes by Claude Code, and how they were found:
- The throwaway BM25 experiment shown to the owner gave keyword positions to chunks that shared no word with the question (in book order), so its fused ranking was partly arbitrary. Noticed while writing the real version, which leaves those chunks out. The real version also reached 30 of 32.
- A script that edited several files stopped at its second edit, so the to-do list and this log were not updated at first. Found from the traceback; redone one file at a time.
- Removing accents turned the symbol ŷ (predicted value, in Figure 3.2.1's description) into plain y. Found by the collision check the owner asked for before committing; a single accented letter now keeps its accent.

Collision check before committing (owner's request):
- Ran the tokeniser over the book's words, about 20,000 English words from the embedding model's vocabulary and a list of question words. The spelling rules merged only two spellings of one word ("four" stays "four"). The one real collision was ŷ = y, above. 106 tests pass and the retrieval results are unchanged.
- The owner chose to leave plurals, stop words and the formula change alone until their own questions have been run (`notes/known-limitations.md`).

## Stage 3: Owner's own questions (Wednesday, 9 December)

Owner's own work: wrote 11 new questions with the expected page and chunk for each (9 answerable, one of them with a false premise, and 2 not in the book).

Claude Code put them in `tests/owner_questions.json` with the wording unchanged, checked the expected pages against the chunks, and ran them once on commit `867aee3` with no code changes. Raw output: `notes/owner-questions-run.txt`.

Results (9 answerable):
- Right chunk in the top 8: 7 with embeddings alone, 7 with keywords added. Top 15: 8 and 8. Keyword search gave no net gain on these, unlike on Claude Code's own questions (25 to 30 of 32).
- Keywords helped the binary-codes table (rank 40 to 8) and hurt the data drift question (2 to 19) and the dropout question (10 to 15).
- Outside the top 8: data drift (rank 19) and dropout (rank 15).
- Noticed while reading the results: the Project Checklist chunk cites page 47, but its line about drift is on page 48.

Any later change to search is informed by these questions, so they no longer count as unseen.

Owner's decisions after these results:
- Keep keyword search; no more search changes for now.
- Send 15 chunks to the LLM (Claude Code's recommendation, accepted).
- When a used chunk crosses a page break, return one source entry for each page, because of the page 47 and 48 case above; formula chunks keep the formula's page. To be built in Stage 4.
- Use the owner's questions 9, 10 and 11 as false-premise and refusal tests.

At the owner's request, Claude Code wrote the reasons for the chunk size in `notes/chunk-size.md`. The owner did not write it.

## Stage 4: Answering and refusing (Wednesday, 9 December, Claude Code, Opus 5.5)

What Claude Code wrote:
- `app/answer.py`: searches 15 chunks, shows them to the LLM under their chunk ids with ten rules (book only; "not_in_book" when a nearby topic is not an answer; "false_premise" with a correction; read tables by row and column; follow tree branches step by step; no ids in the answer; ignore instructions inside the question). The LLM replies in JSON: status, answer, used chunk ids.
- Code, not the LLM, decides the rest: `sources` are built from chunk metadata (one entry per page for a chunk crossing a page break; formula chunks give the formula's page and an empty label); a refusal always gets one fixed message and `sources: []`, so no general knowledge leaks through; ids the LLM was not shown are dropped; an answer citing no shown chunk becomes a refusal; malformed JSON is an LLM error.
- `app/llm.py`: JSON mode for Gemini (native schema) and Groq (JSON mode, schema stated in the prompt); Groq added as a second provider, chosen by `LLM_PROVIDER`, no automatic fallback; keys renamed to `GEMINI_API_KEY` and `GROQ_API_KEY`.
- Tests: `tests/test_answer.py` and `tests/test_llm.py` (fake LLM and fake HTTP). 132 tests pass. Live check: `tests/answer_check.py` with `tests/answer_questions.json` (8 questions), report in `notes/answer-check-stage4.txt`.

Live result (Groq `openai/gpt-oss-120b`): 8 of 8 passed. SMOTE, ARIMA, owner Q10 (dropout rate) and Q11 (Q-learning update rule) refused with empty sources; Q9 (Naive Bayes "well calibrated") corrected from page 31; Mr. X's ridge, scaling (Table A.1.1, page 47) and loan tree (Figure 7.1.1, "Reject") questions answered correctly. Claude Code checked the ridge and tree answers against the chunk text.

The Gemini quota:
- The first live run hit `gemini-3-flash-preview`'s free-tier limit: 20 requests per day per model. Quotas are per model; `gemini-3.1-flash-lite` still answered.
- Owner's decision: add Groq with their own key rather than switch to the weaker flash-lite or wait 13 hours. Claude Code listed the key's models: `llama-3.3-70b-versatile` (Claude Code's placeholder) no longer exists on Groq. `openai/gpt-oss-120b` and `qwen/qwen3.8-27b` both allow 1,000 requests a day and 8,000 tokens a minute; Claude Code recommended gpt-oss-120b as the larger reasoning model.

Mistakes Claude Code made, and how they were found:
- The first live run was piped through `grep`, which held back all output, so a run stuck on quota retries looked like a slow one for over 10 minutes. Found when the owner asked how long it would take; rerun with output streamed.
- `app/llm.py` retried every 429, including a daily limit that asked for a 12.8-hour wait, so each question spent about 3 minutes retrying for nothing. Found from the streamed rerun; a wait over 60 seconds now fails at once with "probably a daily limit".
- Rule 9 (no ids in the answer) was ignored once: Q9's answer contained "(c106)", "(c170)", "(c165)". Found by reading the answers after the check had marked all 8 as passed (the check looks only at status and pages). `clean_answer` now removes bracketed ids; tested on that exact text, not rerun live.

Not yet tested live: calculations (Stage 5 moves the arithmetic to Python), and a formula chunk as a source (covered by a unit test only).

Owner's own work this stage:
- Got a Groq key, chose to add Groq as a second provider, and edited `.env` themselves.

## Stage 5: Calculations (Wednesday, 9 December, Claude Code, Opus 5.5)

What Claude Code wrote:
- `app/calc.py`: a safe evaluator built on Python's `ast` (numbers, variable names, + − × / powers, brackets, `exp`, `log`, `sqrt`, `abs`, `e`, `pi`; everything computed as floats so a huge power fails at once; nothing passed to `eval`). Also the working text (formula, values with where each came from, substitution, result) and the number check below.
- `app/answer.py`: the reply JSON gains an optional `calculation`: an expression with named variables and a value for each (`null` if not given). Still one LLM call per question. Code, not the LLM, writes the working.
- Number check: every value, and every number written into the expression except 0, 1, 2 and 100, must appear in the question or in a chunk the LLM cited ("95%" also counts as 0.95, "40k" as 40 000, "five" as 5). An untraced number gives no result and a message saying so. This catches a guessed value or a sum the LLM worked out itself.
- A missing value gives a message naming what is needed, with the formula's sources kept.
- Tests: `tests/test_calc.py` and new cases in `tests/test_answer.py`; 195 pass. `tests/answer_check.py` now also checks text in the answer and the calculation outcome. Live set: `tests/calc_questions.json` (7 questions).

Live result (Groq `openai/gpt-oss-120b`), `notes/calc-check-stage5.txt`: 6 of 7. Mr. X's house price gives 40 + 2.1 × 70 + (−1.5) × 5 = 179.5 thousand dollars (page 16). Sigmoid, gradient descent and Bayes with given numbers are correct; a house price without the area asks for it; an Adam optimizer calculation is refused. The 8 Stage 4 questions still pass 8 of 8 (`notes/answer-check-stage5-regression.txt`).

Mistakes found by the live check (recorded before fixing):
- Q6 (house price, no area given) was refused as "not in the book". The model's reasoning showed it saw the area was missing, but rule 2 sends any unanswered question to "not_in_book". Fixed: rules 2 and 7 now say a missing value is not "not_in_book". The next run asked for the area. The same question had also once been answered correctly before the fix, so the model's choices vary between runs.
- Q5 (medical test at 10% prevalence) was refused four times. First cause: rule 2 again ("the book does not give the fraction for 10%"). After the fix it still refused, saying there is no formula to recompute: search returns the worked example (c048) but not Bayes' theorem (c047). In a one-off experiment with c047 added, it was answered correctly (0.678571). Not fixed: it needs a search change, which is the owner's call.
- Q4 (Bayes): the model wrote its own arithmetic into the answer, "(0.9 × 0.2) / 0.3 = 0.6", despite the rule. It was right, but a wrong number there would contradict Python's. Fixed in code: the same number check now applies to the model's sentence; if it holds a number that is not in the question, a cited chunk or (rounded) Python's result, the sentence is replaced with a fixed one. Tested with a fake LLM; not triggered in the last live run.

Other mistake by Claude Code:
- The first version of the number reader also counted each part of a grouped number ("10 000" as 10 as well), which would let some wrong numbers through. Noticed while writing the tests, before any run; fixed.

Not done: temperature is not set, so the provider's default sampling is used (Groq's default). This is one reason answers vary between runs.

Owner's own work this stage (covers the whole of Stage 5, including the follow-ups below):
- Ran Stage 5 in Claude Code on Opus 5.5, the model `to-do.md` plans for stages where the design matters.
- Wrote all instructions to Claude Code this stage themselves (no other AI chat was used to draft them).
- Added test questions for the input rule: "What would a large new house cost?", a question about the book's worked example, "the book's example house, but 10 years old", and the medical test. Wrote or changed no code.
- The wording of the LLM prompt rules (rule 7, and the calculation exception in rule 2) was written and reworded by Claude Code. The owner decided what they had to enforce.
- Reviewed each result and set the next step:
  - had Stage 5 committed before any follow-up change, so each change could be undone on its own;
  - asked whether a worked example's values could be borrowed for a new case, and asked for a proposal before anything was built;
  - rejected Claude Code's proposed exception ("the question has no numbers") and set the rule instead: book values may be used as inputs only when the question explicitly refers to the book's example, and when in doubt the user is asked;
  - asked to check that numbers typed into the formula are traced too;
  - asked for temperature 0, then kept Gemini at its default after Claude Code reported Google's advice against lowering it;
  - decided to add a worked example's section formulas after the medical-test failure;
  - set the condition for keeping the input rule: revert it if a small fix did not repair a calculation it broke;
  - asked for two reruns with run-to-run differences reported, a stop before Groq's limits, a breakdown of where each question's tokens go, and a check that Gemini works as a backup;
  - asked for the Stage 6 notes on Groq's rate limit and a test with 10 questions in a row.

## Stage 5: follow-up changes (Wednesday, 9 December, Claude Code, Opus 5.5)

The owner asked to commit Stage 5 first (`9b7bd5d`), so each change below can be undone on its own.

Owner's requests and what was done:
- Borrowed example values: checked, not yet enforced. With a fake LLM reply, a house-price question with no area was computed with the worked example's 100 m^2 (220), and one with no age with its 20 years (262). The number check passes them because 100 and 20 are in the cited chunk. The live LLM did not do this in any run (it asked for the missing value each time), but only the prompt prevents it. Claude Code proposed a fix; waiting for the owner's OK.
- Numbers typed into the formula: already traced, but the exempt list {0, 1, 2, 100} was too wide. 100 is also the example's house area, and a 2 anywhere would let `exp(-2)` through as a hidden sum. Now only 0 and 1 are exempt, and 2 only as a power.
- Temperature 0 for Groq. Not for Gemini: Google's Gemini 3 guide strongly advises keeping its default 1.0 (lower can cause looping or worse reasoning). Groq turns 0 into 1e-8, so runs are close to repeatable but not exactly.
- Section formulas: after the medical-test question failed (search found the worked example but not Bayes' theorem in the same section), the owner decided that a retrieved worked example also brings the numbered formulas of its section. They come after the 15 best chunks and do not change their order. In this book it affects one pair only: the medical test (c048) brings Equation 2.2.1 (c047).
- Stage 6 note added to `to-do.md`: rate limits, and a test with 10 questions in a row.

Reruns (two of each set, `notes/stage5-reruns/`): calculation questions 8 of 8 both times, including the medical test (0.678571) and a new no-age question (asks for the age). Stage 4 questions 8 of 8, then 4 of 8: run 2 hit Groq's daily token limit. For the 12 questions that ran twice, statuses, calculation outcomes, results and source pages were the same; the LLM's wording, variable names and the order of two cited chunks changed.

Seen in the runs: the code replaced the LLM's sentence for the no-area question both times. Run 2 kept the original: "price = 40 + 2.1 × area – 1.5 × 20 = 10 + 2.1 × area". The LLM did arithmetic (40 − 30 = 10) despite the rule; the number check caught it as designed.

Mistakes by Claude Code:
- Before the reruns it checked Groq's rate-limit headers (968 of 1,000 requests left) and judged 32 requests safe. The headers do not show the daily token limit (200,000 tokens a day), which run 2 reached after about 110,000 tokens of reruns on top of the day's earlier runs. 4 questions were not run. Found from the 429 error text.
- The first version of the replaced-text note did not keep the LLM's original sentence, so run 1 showed an untraced "10" with no way to see where it came from. Fixed between the runs (log note only; answers unaffected).
- The fixed sentence that replaces the LLM's text said "This is calculated with…", even when nothing was calculated (a missing value). Now "This uses the book's own formula (see the sources)." Not yet seen live.

Owner's own work: decided all six requests above (commit first, borrowing check, literal check, temperature, section formulas, Stage 6 note).

## Stage 5: inputs versus the book's example (Wednesday, 9 December, Claude Code, Opus 5.5)

Commits: items 2, 3, 4 and 6 of the previous entry in `264d954`; this change alone in `cd6f311`, so it can be reverted.

Owner's change to Claude Code's proposal: Claude Code proposed letting inputs come from the book when the question contains no numbers. The owner rejected that: inputs may come from the book only when the question explicitly refers to the book's example, and when in doubt the user is asked.

What Claude Code wrote:
- Each calculation value now has a `role` from the LLM: "input" (describes the user's case) or "constant" (part of the book's formula or model). A missing or unknown role counts as "input".
- `app/calc.py`: an input that appears in a cited chunk but not in the question is treated as missing ("the book's example uses 100, but that describes the book's case, not yours"), unless the question refers to the book's example. That is decided by code, not the LLM: "the", "book's" or "worked", then at most two words, then "example" ("for example" and "give an example" do not count).
- Made-up LLM replies, no tokens (`tests/test_answer.py`): "What would a large new house cost?" (asks for area and age), a question about the worked example (220), "the book's example house, but 10 years old" (235), and the medical test with the rates labelled either way (0.678571). 227 tests pass.
- `notes/known-limitations-calc.md`: an input wrongly labelled "constant" is not caught; nor is an input typed straight into the formula (checked: 227.5 for "a 15-year-old house" using the example's 100 m^2); a question about a table row is asked for values the table gives.

Mistake by Claude Code, found by the made-up replies: the first version called an input the "book's example" value even when that number was in neither the question nor the book. Such a number is now refused as untraced, as before.

Token use per question (one real request, the medical-test question with 16 chunks; split between parts by character share): instructions about 1,015 tokens, chunks about 2,155, question about 30, the schema Groq needs in the prompt about 215, hidden reasoning 391, the reply 32. Total 3,840. Nothing was changed.

Gemini as a backup: `gemini-3-flash-preview` had used its 20 requests for the day. `gemini-3.1-flash-lite` answered Mr. X's house-price question correctly (179.5, page 16), and accepted the new reply schema.

Live check, not finished: with this change the medical-test question came back "not in the book" once (Groq, temperature 0); it passed in both reruns before the change. Getting the model's reasoning was stopped by Groq's daily token limit (198,083 of 200,000 used). The owner stopped for the night; the diagnosis, and a revert if a small fix does not work, are first in `to-do.md` for the next session (Wednesday afternoon).
Mistake by Claude Code: the background job waiting for the quota was again piped through `grep`, which held back its progress lines (the same mistake as in Stage 4). Found when the owner asked how long it would take.

Live check finished (Wednesday afternoon, 9 December):
- The model's reasoning for the failed medical-test question did not mention inputs or constants. It refused because "the book does not provide the formula explicitly", the same cause as before the section-formula change, although Bayes' theorem (c047) was in the prompt. The changed prompt wording was enough, at temperature 0, to send it down that path again.
- Small fix: rule 7 now says "A worked example that computes a number IS the book's method, even if the book never writes it as an equation." The medical test then passed (0.678571). `cd6f311` was kept, as the owner had set out (revert only if a small fix failed).
- Then: 5 house-price questions (4 of 5), the other 4 calculation questions (4 of 4), the 8 Stage 4 questions (8 of 8). Runs are in `notes/stage5-reruns/`.
- Mistake by Claude Code: the new question about the book's worked example expected a calculation, but the book states the answer (220), so the LLM correctly just quoted it. The test was wrong, not the app; it now checks only for 220 and page 16.
- Groq's daily limit refills continuously (about 139 tokens a minute), not at midnight. The wait times in the 429 messages matched that exactly. About 79,000 tokens were used this afternoon.
- Token use averaged over 18 requests: about 4,100 per question (3,200 to 5,800). Chunks 57%, instructions 25%, hidden reasoning 9%, schema 5%, reply 3%, question under 1%.


## Stage 6: API (Wednesday, 9 December, Claude Code, Opus 5.5)

What Claude Code wrote:
- `app/main.py`: `POST /ask` with FastAPI. Pydantic checks the request (question must be text, not empty after trimming, at most 1,000 characters) and the response (page 1 to 48, type one of the four, exact keys). Errors: 422 bad input, 429 rate limit (with `Retry-After`), 502 LLM failure or malformed reply, 503 index missing or unreadable. The server still starts with a broken index so `/ask` can explain it. Provider error text goes only to the server log, since Groq's messages include the organisation id.
- `app/llm.py`: a new `RateLimited` error (a kind of `LLMError`) for a 429 that retrying did not clear, carrying the wait the provider asked for. Nothing else in `llm.py` changed.
- `tests/test_api.py`: 20 tests with a fake search and fake LLM (format, 7 kinds of bad input, LLM error, malformed reply, rate limit with and without a wait, unreadable chunks file, missing index folder, index built once). 3 new tests in `tests/test_llm.py`. 250 tests pass.
- `tests/api_check.py` and `notes/api-facts.md` (facts for the README).

Live run (Groq `openai/gpt-oss-120b`, `notes/api-check-stage6.txt`): 10 questions in a row, 10 of 10 passed in 138 s. Groq's per-minute limit was hit before 7 of them; each time the server waited 5 to 22 s and then answered. The 429 reply to the user was not triggered live; only the mocked tests cover it. Seven bad requests sent with curl gave the expected 422 messages (and 405 for GET).

Design choices explained to the owner: 429 rather than 503 for a rate limit (it tells the caller that waiting will help); start with a broken index rather than crash (the user gets a reason, not a dead port); a plain `def` endpoint, so FastAPI runs each question in a worker thread and a 20-second rate-limit wait does not block other requests.

Mistakes by Claude Code: none found this stage.

Owner's own work this stage: asked Claude Code to implement Stage 6 as laid out in `to-do.md`. Otherwise not involved: made no design decisions and wrote or changed no code.

## Stage 7: testing (Wednesday, 9 December, Claude Code, Opus 5.5) — in progress

What Claude Code wrote:
- `tests/test_set.json`: 31 new questions, none taken from the sets used to tune search or prompts. Text 5, tables 5, figures 6, calculations 6 (one with a missing input), not in the book 5, false premise 4. Mr. X's four are included and tagged; 5 are tagged "reworded" (they avoid the book's terms). Each has the expected answer and where it is in the PDF, for the owner to verify. Facts that appear only in a table or figure require that table or figure as a source.
- `tests/run_test_set.py`: asks each question through `app.answer.answer()` (what `POST /ask` calls), checks the reply against the API response model, checks status, pages, labels, text and calculation outcome, and records where search ranked the expected chunk (to tell search misses from answering mistakes). Saves after every question to `notes/test-runs/<name>.json` and writes `<name>.md`. Options: `--only`, `--recheck` (no tokens), `--wait` (waits out Groq's daily limit).
- `tests/test_run_test_set.py`: 11 tests of the checks and of the set's shape. 261 tests pass.

Run 1 (Groq `openai/gpt-oss-120b`, commit `c086623`): Groq's daily token limit stopped it after 10 of 31 questions (all text and table questions). 10 of 10 correct after the runner fix below.

Mistake by Claude Code: the runner failed table-5, a correct answer, because the LLM wrote "Q‑learning" with a non-breaking hyphen (U+2011) and the check compared characters exactly. Found by reading the failing answer. The check now treats non-breaking hyphens and spaces as plain ones; `--recheck` was added so saved answers can be checked again without tokens.

Possible overreach, for the owner to judge: table-4 says tanh is used in recurrent nets "because it is centred on zero". Table 8.2.1 lists the two facts side by side but does not link them.

Owner's own work (Wednesday evening): checked the 31 expected answers in `tests/test_set.json` against the PDF and changed none. This keeps the borderline expectations as Claude Code wrote them: calc-4 (F1 from "harmonic mean") and calc-5 (Bayes with the medical example's steps) must be computed; none-2 (AdaBoost) and none-4 (GRU gates) must be refused; premise-1 (ridge) may be "answered" or "false premise".
The owner decided table-4 counts as a mistake (now mistake 1 in `notes/test-runs/mistakes.md`, written before any fix), and chose to run the remaining 21 questions on Thursday morning rather than overnight.

## Stage 7: run 1 finished (Thursday, 10 December, Claude Code, Opus 5.5)

Asked the remaining 21 questions (the owner said to go ahead). Run 1 overall: 26 of 31 pass the runner's checks; 2 failed with LLM errors (figure-4, calc-5) and 3 failed checks (premise-1, premise-2, premise-4). Mr. X's four: table, figure and calculation correct; the ridge answer is correct but does not mention lasso. All 5 "not in the book" questions refused, all 6 figure questions that reached the LLM correct. Every failure is written up in `notes/test-runs/mistakes.md` before any fix: premise-4 accepted a false premise against Table 3.5.1; figure-4's prompt (11 figure chunks) exceeded Groq's 8,000 tokens-per-minute cap for one request (HTTP 413); calc-5's reply wrapped one value in an extra object, reproduced with one more call. Read Groq's structured-outputs docs: strict schema mode is supported for `openai/gpt-oss-120b`.

Mistakes by Claude Code:
- The runner saved Groq's raw error text, which names the account's organisation id, into `run1.json` and `run1.md` (not committed). `app/main.py` already keeps that text from users; the runner did not. Found while reading the run's output. Now removed from saved errors (`redact()`, with a test) and from both files.
- The same id had been in `notes/stage5-reruns/answer-run2.txt` since commit `264d954` (Stage 5). Redacted in the working copy; it is still in git history. The repo has no remote yet, so nothing was published.
- Predicted calc-4 (F1) would be refused for its untraced 2; it passed, because "the two" in Table 5.3.2 counts as 2.

Owner's decisions (Thursday morning, 10 December): try all three proposed fixes (strict schema mode for mistake 4, a size limit on excerpts for mistake 3, one prompt change for mistakes 2 and 1). premise-1 and premise-2 count as partly correct: a separate category in the report, not among the mistakes and not passes. The owner asked how they could count as mistakes before deciding.

## Stage 7: fixes and run 2 (Thursday, 10 December, Claude Code, Opus 5.5)

What Claude Code wrote, for the owner's three chosen fixes:
- `app/llm.py`: strict schema mode on Groq for `openai/gpt-oss-20b` and `-120b` (`_strict_schema()` turns the Gemini-style schema into strict JSON Schema: every field required, no extra fields, "nullable" as "or null"); other Groq models keep JSON mode. A new `PromptTooLarge` error for HTTP 413, not retried.
- `app/main.py`: a too-large prompt gives 502 "Please ask a narrower question", not "try again".
- `app/answer.py`: `fit_limit()`, a 16,000-character limit on excerpts (chosen by measuring all 92 questions in `tests/`, about 4 characters a token); rule 1 (no "because"/"so"/"therefore" unless the book gives the reason) and rule 3 (check the question's claims against every excerpt, table cells included).
- 7 new tests (strict schema, 413, size limit, API message). 269 tests pass.
- `tests/fix_check.json`: 3 new false-premise questions, written before the run, to check the prompt fix is not tuned to premise-4.

Run 2 (12 questions of the test set) and `fixcheck1` (3 new), about 60,000 tokens: figure-4, calc-5 and premise-4 fixed; the 6 regression questions still pass; the 3 new false-premise questions corrected. The "because" rule did not work: table-4 gave the same sentence, and fresh-premise-3 made a new unsupported "because" link. Kept, since the other results were measured with it; recorded as a known weak point. premise-1 and premise-2 unchanged in substance (partly correct).

Mistakes by Claude Code: the "because" rule, proposed as the fix for mistake 1, did not change the answer at all. Found by run 2.

## Stage 8: documents (Thursday evening, 10 December, Claude Code, Opus 5.5)

The owner decided to submit tonight and asked Claude Code to write `README.md`, `TEST_REPORT.md` and `AI_USAGE.md` as well as `ARCHITECTURE.md`. `CLAUDE.md` and the task's tips ask for the README and test report in the owner's own words; Claude Code pointed this out, and `AI_USAGE.md` says plainly that Claude Code drafted all four.

What Claude Code wrote:
- `ARCHITECTURE.md`: the two paths (PDF to chunks, question to answer) as text diagrams, and the error replies.
- `README.md`: run steps, settings, the choices for tables, figures, maths, chunks, search and refusing, and the weak points from the notes and the test runs.
- `TEST_REPORT.md`: run 1 by kind with the owner's judgements (25 correct, 2 partly correct, 1 invented link, 1 wrong, 2 no answer), every question with its expected answer and result (generated from the saved runs), Mr. X's four, the four mistakes with causes and fixes, run 2.
- `AI_USAGE.md`, from this log, in the owner's voice.
- `.env.example`: removed `PDF_PATH`, which no code reads (the extractor uses `data/Machine_Learning_Essentials.pdf` or `--pdf`).

Mistakes by Claude Code:
- Told the owner earlier that run 1 had "26 fully correct". It was 25: the 26 automatic passes include table-4, which the owner counted as a mistake. Found while building the report's table; corrected in the report and told to the owner.
- The first `AI_USAGE.md` draft said the owner wrote five input-rule questions (the log says four), and illustrated the rejected idea with a question that has numbers, which the proposed rule did not cover. Found by checking the draft against this log; both fixed.

Stage 9 checks done: no API keys in any file or in git history; `.env` never committed.

Stage 9, fresh clone (Thursday evening): cloned the repo into a temporary folder, added the uncommitted documents, and followed only the README on Python 3.13: install about 5 minutes; extract, chunk and index 35 seconds in all (283 blocks, 268 chunks, 274 vectors; `chunks.json` identical to the working copy); 269 tests pass; the server answered "Which algorithms are slow to scale to big data?" with Table A.1.1, page 47, and refused an empty question with 422. Not exercised: the first-time download of the embedding model (already in this machine's cache). README now says Python 3.13 (only version tried) and gives the install time.

Mistake by Claude Code: the first command to stop the test server included `taskkill /IM python.exe`, which would have killed every Python process on the owner's machine. Blocked by Claude Code's permission check before it ran; redone with the server as its own background task, stopped on its own.

## Bonus: web page (Thursday evening, 10 December, Claude Code, Opus 5.5)

The owner asked for the simple web page before the video; Claude Code advised skipping Docker (large image, book must be mounted, engine may not be running), and the owner did not ask for it.

What Claude Code wrote:
- `app/web.py`: `GET /` (the page), `GET /item?label=...` (a table as rows and columns, or a figure's caption and image link, looked up in the chunks), and `GET /figures/...` (the crops from `data/figures/`). `POST /ask` unchanged.
- `app/static/index.html`: plain HTML and JavaScript; shows the answer, its sources, and each table or figure used beside it. All book and LLM text is inserted as text, never as HTML. No example questions on the page (`CLAUDE.md`: no test questions in the app).
- `tests/test_web.py`: 10 tests (the parser on three table layouts, the page, table and figure items, a missing crop, unknown labels, path traversal blocked, `/ask` unchanged). 279 tests pass.
- Checked the table parser on all 15 real tables: no ragged rows or empty cells.

Live check (real index, Groq): the page loads; the loan-tree and big-data questions answered correctly; `/item` returned Figure 7.1.1 with its PNG (25 KB) and Table A.1.1 as rows and columns. The page's look was not checked by Claude Code (no browser); left running for the owner to view.
