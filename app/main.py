"""Stage 6: the web API.

Run:   uvicorn app.main:app
Ask:   POST http://127.0.0.1:8000/ask   with   {"question": "your question here"}
Docs:  http://127.0.0.1:8000/docs  (FastAPI's built-in page for trying it out)

The API only checks input, calls app/answer.py and turns failures into clear
HTTP errors. Every error body is {"detail": "a sentence for the user"}:

  422  the question is missing, not text, empty or too long
  429  the LLM provider's rate limit was hit (with a Retry-After header when known)
  502  the LLM failed or replied in the wrong shape, or refused the prompt as too large
  503  the chunks or the search index are missing or unreadable

The provider's own error text goes to the server log, not to the user: Groq's
messages include the account's organisation id.
"""

from __future__ import annotations

import logging
import math
import time
from contextlib import asynccontextmanager
from typing import Callable, Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from app import answer as answering
from app import llm
from app.retrieval import IndexNotReady, Retriever
from app.web import add_web_page

# The longest question in our test sets is under 200 characters. 1,000 leaves
# plenty of room while keeping a pasted essay from filling the prompt.
MAX_QUESTION_CHARS = 1000
PDF_PAGES = 48

NOT_READY_MESSAGE = ("The book's search index is missing or unreadable, so no question "
                     "can be answered. Run python -m ingest.chunk and python -m ingest.index, "
                     "then restart the server.")
LLM_FAILED_MESSAGE = "The language model failed to give a usable answer. Please try again."
TOO_LARGE_MESSAGE = ("This question matched more of the book than the language model accepts "
                     "in one request. Please ask a narrower question.")

log = logging.getLogger("uvicorn.error")  # uvicorn prints this logger to the console


class AskRequest(BaseModel):
    question: str

    @field_validator("question")
    @classmethod
    def usable_question(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("The question is empty.")
        if len(value) > MAX_QUESTION_CHARS:
            raise ValueError(f"The question is too long ({len(value)} characters; "
                             f"the limit is {MAX_QUESTION_CHARS}).")
        return value


class Source(BaseModel):
    section: str
    page: int = Field(ge=1, le=PDF_PAGES)
    type: Literal["text", "table", "figure", "formula"]
    label: str


class AskResponse(BaseModel):
    answer: str
    sources: list[Source]


def _validation_message(exc: RequestValidationError) -> str:
    """FastAPI's list of input errors as one readable sentence."""
    messages = []
    for error in exc.errors():
        message = str(error.get("msg", "")).removeprefix("Value error, ")
        if error.get("type") == "missing":
            message = 'The request needs a "question" field.'
        elif error.get("type") == "json_invalid":
            message = "The request body is not valid JSON."
        elif error.get("type") == "string_type":
            message = 'The "question" must be text.'
        if message not in messages:
            messages.append(message)
    return " ".join(messages) or "The request is not valid."


def _rate_limit_message(retry_after: float | None) -> str:
    if retry_after is None:
        return "The language model's rate limit was reached. Please try again later."
    minutes = math.ceil(retry_after / 60)
    wait = "a minute" if minutes <= 1 else f"{minutes} minutes"
    return f"The language model's rate limit was reached. Please try again in about {wait}."


def create_app(retriever=None, generate: Callable[..., str] = llm.generate,
               make_retriever: Callable[[], object] = Retriever) -> FastAPI:
    """Build the app. Tests pass a fake `retriever` and `generate`; the server
    builds the real Retriever once at startup."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.retriever = retriever
        if retriever is None:
            try:
                app.state.retriever = make_retriever()
            except IndexNotReady as exc:  # start anyway, so /ask can explain the problem
                log.error("Search index not ready: %s", exc)
        yield

    app = FastAPI(title="Machine Learning Essentials chatbot", lifespan=lifespan,
                  description="Answers questions only from the book, with its sources.")

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request: Request, exc: RequestValidationError):
        return JSONResponse(status_code=422, content={"detail": _validation_message(exc)})

    # A plain `def`: FastAPI runs it in a worker thread, so a slow LLM call
    # (with its rate-limit waits) does not block other requests.
    @app.post("/ask", response_model=AskResponse)
    def ask(body: AskRequest, request: Request):
        searcher = request.app.state.retriever
        if searcher is None:
            raise HTTPException(503, NOT_READY_MESSAGE)
        started = time.perf_counter()
        try:
            result = answering.answer(body.question, searcher, generate)
        except llm.RateLimited as exc:
            log.warning("Rate limited: %s", exc)
            headers = {"Retry-After": str(math.ceil(exc.retry_after))} if exc.retry_after else None
            raise HTTPException(429, _rate_limit_message(exc.retry_after), headers=headers)
        except llm.PromptTooLarge as exc:  # asking again would fail the same way
            log.error("Prompt too large: %s", exc)
            raise HTTPException(502, TOO_LARGE_MESSAGE)
        except llm.LLMError as exc:
            log.error("LLM error: %s", exc)
            raise HTTPException(502, LLM_FAILED_MESSAGE)
        log.info("Answered in %.1fs: status=%s used=%s %s", time.perf_counter() - started,
                 result.status, result.used_ids, result.note)
        return result.response()

    add_web_page(app)  # GET / (a simple page), GET /item, GET /figures/...: see app/web.py
    return app


app = create_app()
