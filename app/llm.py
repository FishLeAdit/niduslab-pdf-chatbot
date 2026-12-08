"""The one place that talks to the LLM provider.

Settings come from .env: LLM_API_KEY, LLM_PROVIDER, LLM_MODEL. Only Gemini is
implemented; another provider would be added here without touching the callers.
"""

from __future__ import annotations

import base64
import os
import time
from dataclasses import dataclass

import httpx
from dotenv import load_dotenv

GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta"
RETRY_STATUSES = {429, 500, 502, 503, 504}  # rate limit or a temporary server problem
MAX_ATTEMPTS = 4
MAX_WAIT = 60.0  # seconds


class LLMError(Exception):
    """The LLM could not be configured or did not return a usable answer."""


@dataclass
class Settings:
    api_key: str
    model: str


def load_settings() -> Settings:
    load_dotenv()
    key = os.getenv("LLM_API_KEY", "").strip()
    if not key or key == "your-key-here":
        raise LLMError("LLM_API_KEY is missing. Copy .env.example to .env and put your key in it.")
    provider = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
    if provider != "gemini":
        raise LLMError(f"LLM_PROVIDER={provider!r} is not supported. Use 'gemini'.")
    model = os.getenv("LLM_MODEL", "").strip()
    if not model:
        raise LLMError("LLM_MODEL is missing from .env.")
    return Settings(key, model)


def _error_message(resp: httpx.Response) -> str:
    try:
        message = resp.json()["error"]["message"]
    except (ValueError, KeyError, TypeError):
        message = resp.text
    return " ".join(message.split())[:300]


def _retry_delay(resp: httpx.Response | None, attempt: int) -> float:
    """Wait as long as the provider asks, otherwise 5, 10, 20 seconds."""
    if resp is not None:
        try:
            for detail in resp.json()["error"]["details"]:
                if "retryDelay" in detail:  # for example "37s"
                    return min(float(detail["retryDelay"].rstrip("s")) + 1, MAX_WAIT)
        except (ValueError, KeyError, TypeError):
            pass
    return min(5.0 * 2 ** attempt, MAX_WAIT)


def generate(prompt: str, image_png: bytes | None = None, *, settings: Settings | None = None,
             client: httpx.Client | None = None, sleep=time.sleep) -> str:
    """Send a prompt (and optionally a PNG image) and return the model's text.

    `client` and `sleep` exist so tests can run without the network or waiting.
    """
    settings = settings or load_settings()
    parts: list[dict] = [{"text": prompt}]
    if image_png is not None:
        parts.append({"inline_data": {"mime_type": "image/png",
                                      "data": base64.b64encode(image_png).decode("ascii")}})
    # The token limit also covers the model's hidden "thinking", so keep it generous.
    body = {"contents": [{"parts": parts}], "generationConfig": {"maxOutputTokens": 8192}}
    url = f"{GEMINI_BASE}/models/{settings.model}:generateContent"

    own_client = client is None
    client = client or httpx.Client(timeout=120)
    try:
        for attempt in range(MAX_ATTEMPTS):
            resp, failure = None, ""
            try:
                resp = client.post(url, headers={"x-goog-api-key": settings.api_key}, json=body)
            except httpx.TransportError as exc:  # no connection, timeout, ...
                failure = f"network error: {type(exc).__name__}"
            if resp is not None:
                if resp.status_code == 200:
                    return _text_of(resp)
                failure = f"HTTP {resp.status_code}: {_error_message(resp)}"
                if resp.status_code not in RETRY_STATUSES:
                    break
            if attempt < MAX_ATTEMPTS - 1:
                wait = _retry_delay(resp, attempt)
                print(f"  {failure[:100]} ... retrying in {wait:.0f}s")
                sleep(wait)
        raise LLMError(f"{settings.model}: {failure}")
    finally:
        if own_client:
            client.close()


def _text_of(resp: httpx.Response) -> str:
    """Pull the answer out of a Gemini response, refusing partial or empty ones."""
    try:
        candidate = resp.json()["candidates"][0]
        reason = candidate.get("finishReason", "")
        text = "".join(p.get("text", "") for p in candidate["content"]["parts"]
                       if not p.get("thought")).strip()
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise LLMError("The provider returned a response with no answer in it.") from exc
    if reason not in ("", "STOP"):
        raise LLMError(f"The answer was cut off (finishReason={reason}).")
    if not text:
        raise LLMError("The provider returned an empty answer.")
    return text
