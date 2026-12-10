# How I used AI

I used AI a lot, and for almost all of the writing: nearly every line of code,
every test, the design notes and all four documents (this one included) were
written by Claude Code. My part was directing it, reviewing what it produced,
checking results against the book, and making the decisions listed below. Every
step is recorded as it happened in [`notes/ai-log.md`](notes/ai-log.md), with what
the AI wrote, what I decided and the mistakes found along the way.

This note was drafted by Claude Code from that log, at my request.

## Tools and what I used them for

| Tool | Used for |
|---|---|
| **Claude (chat)** | Reading the task, inspecting the book, and drafting the project plan (`CLAUDE.md`, `to-do.md`). Later, a separate chat that had not seen the code suggested nine changes to the chunking plan, which I passed on. |
| **Claude Code** in VS Code (Opus 5.5, Sonnet 5.5, Haiku 5.5) | Writing the code, tests and notes, stage by stage; running the checks; drafting README, ARCHITECTURE, TEST_REPORT and this file. I picked the model per stage: Opus for design and debugging, Sonnet for most coding, Haiku for setup. |
| **Gemini** `gemini-3-flash-preview` | Part of the tool, not an assistant: it described the 18 figure images once (`ingest/describe_figures.py`). The descriptions are saved, so the app does not need it. |
| **Groq** `openai/gpt-oss-120b` | Part of the tool: the LLM that answers questions at run time. |

## Who wrote what

**Mostly written by AI (Claude Code):**
- All code in `app/` and `ingest/`, and all tests in `tests/`.
- The wording of the LLM prompt's rules. I decided what they had to enforce.
- The 31 test questions and their expected answers, and the 40 search-check questions.
- The notes in `notes/`, and `README.md`, `ARCHITECTURE.md`, `TEST_REPORT.md` and
  this file. The task asked for the README and test report in my own words; I ran
  out of time and had Claude Code draft them on the last evening. I am saying so
  here rather than presenting them as mine.

**Written, checked or decided by me:**
- I wrote 11 search test questions by hand, with the expected page for each
  (`tests/owner_questions.json`), and four more calculation questions to test the
  input rule below.
- I checked every extracted table and figure crop against the PDF, the corrected
  figure descriptions against the images, and the 31 expected test answers against
  the PDF.
- I got the API keys and set up `.env` myself, and chose to add Groq when Gemini's
  free tier ran out (20 requests a day).
- Design decisions, among them:
  - correct the vision model's six wrong figure descriptions by hand instead of
    rerunning it, which could add new mistakes;
  - keep the extracted book text and crops out of the public repo, since they would
    publish the book;
  - keep keyword search after seeing it did not help on my own questions as much as
    on Claude Code's;
  - send 15 chunks to the LLM, and give one source per page when a chunk crosses a
    page break;
  - the rule for where calculation inputs may come from (below);
  - commit before each follow-up change, so each could be undone on its own;
  - in testing: which failures count as mistakes, which count as partly correct, and
    which fixes to try.
- I wrote no code myself.

## One AI idea I did not accept

In Stage 5, I asked whether a calculation could quietly borrow a value from the
book's worked example. For example, the house-price example uses a 100 m² house,
20 years old. Claude Code proposed allowing book values as inputs whenever the
question contains no numbers of its own.

I rejected that. Under that rule, "What would a large new house cost?" has no
numbers, so it would be answered with the example's 100 m² and 20 years: a
confident price for a house the user never described. I set a stricter rule
instead: a value describing the user's case must come from the question, unless
the question explicitly asks about the book's own example; when in doubt, the tool
asks for the value. Claude Code then built that rule. For that question the tool
now names the area and age it needs and says "I will not guess".

## One mistake the AI made, and how I found it

The same question exposed a mistake in Claude Code's earlier work. Its calculator
checked that every number the LLM used appears in the question or in a cited
chunk, to stop guessed values. When I asked about borrowing, Claude Code tested the
check with a made-up LLM reply: a house-price question with no area was computed
with the example's 100 m², giving 220. The check passed it, because 100 is in the
cited chunk. The live LLM had never done this, but only the prompt was preventing
it. It was fixed with the input rule above.

Other AI mistakes found along the way (all in `notes/ai-log.md`):
- **Gemini** described Figure 5.5.1 as the gap between training and validation loss
  "narrowing" before early stopping, when it widens: the opposite of the figure's
  point. Found when every description was compared with its image, and fixed by hand.
- **Claude Code's** fix for an invented "because" in an answer (a prompt rule) did not
  work. Found when the test was rerun; it is listed as a weak point in the README.
- **Claude Code's** test runner saved Groq's error messages, which contain my
  account's organisation id, into the results files. Found when it read the run's
  output; the id is now removed before saving.
- **Claude Code** assumed a figure-heavy prompt would fit Groq's per-request limit;
  a test question proved it wrong, and a size limit was added.
