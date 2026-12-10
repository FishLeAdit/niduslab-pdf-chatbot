"""The one place that talks to the LLM provider.

Settings come from .env:
  LLM_PROVIDER    gemini or groq
  LLM_MODEL       the model name at that provider
  GEMINI_API_KEY  or GROQ_API_KEY, whichever provider is chosen

Callers only use generate(); switching provider is a change to .env, not to code.
There is no automatic fallback from one provider to the other, so a test run always
uses one known model.
"""

from __future__ import annotations

import base64
import json
import os
import time
from dataclasses import dataclass

import httpx
from dotenv import load_dotenv

GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
PROVIDERS = ("gemini", "groq")
RETRY_STATUSES = {429, 500, 502, 503, 504}  # rate limit or a temporary server problem
MAX_ATTEMPTS = 4
MAX_WAIT = 60.0  # seconds; a provider asking for longer (a daily limit) is not waited for
MAX_TOKENS = 8192  # also covers the model's hidden "thinking", so keep it generous
# Groq: 0 makes answers repeatable between runs (Groq turns 0 into 1e-8, so nearly
# but not exactly). Gemini is left at its default of 1.0: Google's Gemini 3 guide
# warns that a lower temperature can cause looping or worse reasoning.
GROQ_TEMPERATURE = 0
# Groq models that support strict structured outputs (constrained decoding): the reply
# cannot break the schema. Listed in Groq's structured-outputs docs (read 10 December
# 2026). Other Groq models fall back to JSON mode, which only promises valid JSON.
GROQ_STRICT_MODELS = ("openai/gpt-oss-20b", "openai/gpt-oss-120b")


class LLMError(Exception):
    """The LLM could not be configured or did not return a usable answer."""


class RateLimited(LLMError):
    """The provider kept saying "too many requests" (HTTP 429), or asked for a wait
    longer than MAX_WAIT. `retry_after` is the wait it asked for, in seconds, if any."""

    def __init__(self, message: str, retry_after: float | None = None):
        super().__init__(message)
        self.retry_after = retry_after


class PromptTooLarge(LLMError):
    """The provider refused the prompt as too large (HTTP 413). Asking again cannot help."""


@dataclass
class Settings:
    api_key: str
    model: str
    provider: str = "gemini"


def load_settings() -> Settings:
    load_dotenv()
    provider = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
    if provider not in PROVIDERS:
        raise LLMError(f"LLM_PROVIDER={provider!r} is not supported. Use one of {PROVIDERS}.")
    key_name = f"{provider.upper()}_API_KEY"
    key = os.getenv(key_name, "").strip()
    if not key or key == "your-key-here":
        raise LLMError(f"{key_name} is missing. Copy .env.example to .env and put your key in it.")
    model = os.getenv("LLM_MODEL", "").strip()
    if not model:
        raise LLMError("LLM_MODEL is missing from .env.")
    return Settings(key, model, provider)


# ---------------------------------------------------------------- requests per provider

def _gemini_request(settings: Settings, prompt: str, image_png: bytes | None,
                    json_schema: dict | None) -> tuple[str, dict, dict]:
    parts: list[dict] = [{"text": prompt}]
    if image_png is not None:
        parts.append({"inline_data": {"mime_type": "image/png",
                                      "data": base64.b64encode(image_png).decode("ascii")}})
    config: dict = {"maxOutputTokens": MAX_TOKENS}
    if json_schema is not None:  # Gemini's "structured output": the reply must fit the schema
        config.update(responseMimeType="application/json", responseSchema=json_schema)
    url = f"{GEMINI_BASE}/models/{settings.model}:generateContent"
    return url, {"x-goog-api-key": settings.api_key}, {"contents": [{"parts": parts}],
                                                       "generationConfig": config}


def _standard_schema(schema):
    """Gemini's schema style ("OBJECT", "STRING") as standard JSON Schema ("object", "string")."""
    if isinstance(schema, dict):
        return {k: v.lower() if k == "type" and isinstance(v, str) else _standard_schema(v)
                for k, v in schema.items()}
    if isinstance(schema, list):
        return [_standard_schema(v) for v in schema]
    return schema


def _strict_schema(schema: dict) -> dict:
    """Gemini's schema style as the JSON Schema that strict mode needs: every object
    lists all its properties as required and allows no others, and a "nullable" field
    becomes "this or null"."""
    schema = dict(schema)
    nullable = schema.pop("nullable", False)
    if isinstance(schema.get("type"), str):
        schema["type"] = schema["type"].lower()
    if "properties" in schema:
        schema["properties"] = {k: _strict_schema(v) for k, v in schema["properties"].items()}
        schema["required"] = list(schema["properties"])
        schema["additionalProperties"] = False
    if "items" in schema:
        schema["items"] = _strict_schema(schema["items"])
    return {"anyOf": [schema, {"type": "null"}]} if nullable else schema


def _groq_request(settings: Settings, prompt: str, image_png: bytes | None,
                  json_schema: dict | None) -> tuple[str, dict, dict]:
    if image_png is not None:
        raise LLMError("Images are only sent to Gemini. Set LLM_PROVIDER=gemini to describe figures.")
    body: dict = {"model": settings.model, "max_completion_tokens": MAX_TOKENS,
                  "temperature": GROQ_TEMPERATURE}
    if json_schema is not None and settings.model in GROQ_STRICT_MODELS:
        # Groq constrains the reply to the schema, so it is not repeated in the prompt.
        # The caller still checks the reply.
        body["response_format"] = {"type": "json_schema", "json_schema": {
            "name": "reply", "strict": True, "schema": _strict_schema(json_schema)}}
    elif json_schema is not None:
        # JSON mode works on every Groq model but only promises valid JSON, so the
        # shape is stated in the prompt and the caller checks the reply.
        prompt += ("\n\nReply with one JSON object that follows this JSON Schema:\n"
                   + json.dumps(_standard_schema(json_schema)))
        body["response_format"] = {"type": "json_object"}
    body["messages"] = [{"role": "user", "content": prompt}]
    return GROQ_URL, {"Authorization": f"Bearer {settings.api_key}"}, body


def _gemini_text(data: dict) -> str:
    candidate = data["candidates"][0]
    reason = candidate.get("finishReason", "")
    text = "".join(p.get("text", "") for p in candidate["content"]["parts"] if not p.get("thought"))
    if reason not in ("", "STOP"):
        raise LLMError(f"The answer was cut off (finishReason={reason}).")
    return text


def _groq_text(data: dict) -> str:
    choice = data["choices"][0]
    if choice.get("finish_reason") not in (None, "stop"):
        raise LLMError(f"The answer was cut off (finish_reason={choice['finish_reason']}).")
    return choice["message"]["content"] or ""


REQUEST = {"gemini": _gemini_request, "groq": _groq_request}
TEXT = {"gemini": _gemini_text, "groq": _groq_text}


# ---------------------------------------------------------------- shared

def _error_message(resp: httpx.Response) -> str:
    try:
        message = resp.json()["error"]["message"]
    except (ValueError, KeyError, TypeError):
        message = resp.text
    return " ".join(message.split())[:300]


def _asked_delay(resp: httpx.Response) -> float | None:
    """How long the provider asked us to wait, if it said."""
    try:  # Gemini puts it in the error body, for example "37s"
        for detail in resp.json()["error"]["details"]:
            if "retryDelay" in detail:
                return float(detail["retryDelay"].rstrip("s"))
    except (ValueError, KeyError, TypeError):
        pass
    try:  # Groq (and most HTTP servers) use the Retry-After header, in seconds
        return float(resp.headers["retry-after"])
    except (KeyError, ValueError):
        return None


def _text_of(resp: httpx.Response, provider: str) -> str:
    """Pull the answer out of a response, refusing partial or empty ones."""
    try:
        text = TEXT[provider](resp.json()).strip()
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise LLMError("The provider returned a response with no answer in it.") from exc
    if not text:
        raise LLMError("The provider returned an empty answer.")
    return text


def generate(prompt: str, image_png: bytes | None = None, *, json_schema: dict | None = None,
             settings: Settings | None = None, client: httpx.Client | None = None,
             sleep=time.sleep) -> str:
    """Send a prompt (and, for Gemini, optionally a PNG image) and return the model's text.

    With `json_schema`, the provider is told to reply with JSON in that shape; the
    caller still parses and checks it. Rate limits and server errors are retried
    unless the provider asks for a wait longer than MAX_WAIT (a daily limit).
    `client` and `sleep` exist so tests can run without the network or waiting.
    """
    settings = settings or load_settings()
    url, headers, body = REQUEST[settings.provider](settings, prompt, image_png, json_schema)

    own_client = client is None
    client = client or httpx.Client(timeout=120)
    try:
        asked = None
        for attempt in range(MAX_ATTEMPTS):
            resp, failure = None, ""
            try:
                resp = client.post(url, headers=headers, json=body)
            except httpx.TransportError as exc:  # no connection, timeout, ...
                failure = f"network error: {type(exc).__name__}"
            if resp is not None:
                if resp.status_code == 200:
                    return _text_of(resp, settings.provider)
                failure = f"HTTP {resp.status_code}: {_error_message(resp)}"
                if resp.status_code not in RETRY_STATUSES:
                    break
            asked = _asked_delay(resp) if resp is not None else None
            if asked is not None and asked > MAX_WAIT:
                failure += f" (the provider asks to wait {asked / 3600:.1f} hours: probably a daily limit)"
                break
            if attempt < MAX_ATTEMPTS - 1:
                wait = min(asked + 1 if asked is not None else 5.0 * 2 ** attempt, MAX_WAIT)
                print(f"  {failure[:100]} ... retrying in {wait:.0f}s", flush=True)
                sleep(wait)
        message = f"{settings.provider} {settings.model}: {failure}"
        if resp is not None and resp.status_code == 429:
            raise RateLimited(message, asked)
        if resp is not None and resp.status_code == 413:
            raise PromptTooLarge(message)
        raise LLMError(message)
    finally:
        if own_client:
            client.close()
