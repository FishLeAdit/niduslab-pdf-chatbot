# API facts (Stage 6, 9 December 2026)

Facts for `README.md` and `TEST_REPORT.md`. Code: `app/main.py`.

## Running it

    uvicorn app.main:app
    curl -X POST http://127.0.0.1:8000/ask -H "content-type: application/json" -d "{\"question\": \"Does ridge regression set weights to exactly zero?\"}"

FastAPI's try-it-out page is at http://127.0.0.1:8000/docs.
Startup takes a few seconds: the embedding model and the index are loaded once, not per question.

## Replies

| HTTP | When | Body |
|---|---|---|
| 200 | answered, false premise corrected, or not in the book | `{"answer": ..., "sources": [...]}` (`sources` is `[]` when not in the book) |
| 422 | question missing, not text, empty or only spaces, over 1,000 characters, or body not JSON | `{"detail": "The question is empty."}` and similar |
| 429 | Groq's rate limit still hit after retrying, or Groq asks for a wait over 60 s (daily limit) | `{"detail": "... try again in about N minutes."}`, plus a `Retry-After` header in seconds when Groq gave one |
| 502 | the LLM failed, or replied in the wrong shape | `{"detail": "The language model failed to give a usable answer. Please try again."}` |
| 503 | `data/chunks.json` or the index is missing, unreadable or out of date | `{"detail": "...Run python -m ingest.chunk and python -m ingest.index..."}` |

- The server still starts when the index is unreadable, so `/ask` can say what is wrong.
- The provider's own error text goes only to the server console, because Groq's messages include the account's organisation id.
- The response model checks every source: page 1 to 48, type one of text, table, figure, formula. Broken metadata gives a 500, not a wrong page.
- The question is trimmed of surrounding spaces before search. The 1,000-character limit is about five times the longest test question.

## Rate limits (Groq free tier, `openai/gpt-oss-120b`)

- 200,000 tokens a day. This is **not** shown in Groq's rate-limit headers. One question uses about 4,000 tokens, so roughly 50 questions a day. Seen on 9 December, when a check run hit it. The limit refills continuously (about 139 tokens a minute), not at midnight.
- 8,000 tokens a minute: about two questions a minute. `app/llm.py` waits and retries when Groq asks for a wait of 60 s or less (up to 4 attempts), so a short burst of questions is slowed down, not refused.

## 10 questions in a row (`notes/api-check-stage6.txt`)

Run with `python -m tests.api_check` against the live server: the 8 Stage 4 questions, Mr. X's house price and the medical test.

- 10 of 10 passed, 138 s in all.
- Groq's per-minute limit was hit before 7 of the 10 questions. Each time the server waited (5 to 22 s) and then answered. No request failed.
- The 4 "not in the book" questions took 1.3 to 6.1 s. The others took 17 to 26 s, almost all of it waiting for the per-minute limit.
- The 429 reply to the user was **not** triggered live (every wait succeeded). It is covered by the mocked tests in `tests/test_api.py`.
- Seven bad requests sent with curl to the live server: empty, spaces only, no field, a number, not JSON, 1,001 characters (each 422 with the message above), and GET instead of POST (405).
