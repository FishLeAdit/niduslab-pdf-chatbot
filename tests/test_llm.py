"""Checks for app/llm.py with a fake HTTP transport. No real LLM calls."""

import json

import httpx
import pytest

from app import llm
from app.llm import LLMError, Settings, generate

GEMINI = Settings("g-key", "g-model", "gemini")
GROQ = Settings("q-key", "q-model", "groq")
SCHEMA = {"type": "OBJECT", "properties": {"status": {"type": "STRING", "enum": ["a", "b"]}},
          "required": ["status"]}


def run(settings, responses, **kw):
    """Call generate() against canned responses; return (text, requests sent, waits)."""
    queue, sent, waits = iter(responses), [], []

    def handler(request):
        sent.append(request)
        return next(queue)
    client = httpx.Client(transport=httpx.MockTransport(handler))
    text = generate("hi", settings=settings, client=client, sleep=waits.append, **kw)
    return text, sent, waits


def groq_reply(text, reason="stop"):
    return httpx.Response(200, json={"choices": [{"finish_reason": reason,
                                                  "message": {"content": text}}]})


def test_groq_strict_models_get_the_schema_enforced_not_written_in_the_prompt():
    strict = Settings("q-key", "openai/gpt-oss-120b", "groq")
    _, sent, _ = run(strict, [groq_reply('{"status": "a"}')], json_schema=SCHEMA)
    body = json.loads(sent[0].content)
    assert body["response_format"] == {"type": "json_schema", "json_schema": {
        "name": "reply", "strict": True, "schema": {
            "type": "object", "properties": {"status": {"type": "string", "enum": ["a", "b"]}},
            "required": ["status"], "additionalProperties": False}}}
    assert body["messages"] == [{"role": "user", "content": "hi"}]


def test_strict_schema_requires_every_field_and_turns_nullable_into_or_null():
    from app.answer import REPLY_SCHEMA
    schema = llm._strict_schema(REPLY_SCHEMA)
    assert schema["required"] == ["status", "answer", "used_chunk_ids", "calculation"]
    calc, null = schema["properties"]["calculation"]["anyOf"]
    assert null == {"type": "null"} and calc["additionalProperties"] is False
    value = calc["properties"]["values"]["items"]
    assert value["required"] == ["name", "meaning", "role", "value"]
    assert value["additionalProperties"] is False
    assert value["properties"]["value"] == {"anyOf": [{"type": "number"}, {"type": "null"}]}
    assert "nullable" not in json.dumps(schema) and '"OBJECT"' not in json.dumps(schema)


def test_a_prompt_refused_as_too_large_is_not_retried():
    too_big = httpx.Response(413, json={"error": {"message": "Request too large"}})
    with pytest.raises(llm.PromptTooLarge, match="HTTP 413"):
        _, sent, waits = run(GROQ, [too_big])


def test_groq_request_uses_json_mode_and_states_the_schema():
    # Models without strict structured outputs (here "q-model") fall back to JSON mode.
    text, sent, _ = run(GROQ, [groq_reply('{"status": "a"}')], json_schema=SCHEMA)
    assert text == '{"status": "a"}'
    request = sent[0]
    body = json.loads(request.content)
    assert str(request.url) == llm.GROQ_URL
    assert request.headers["authorization"] == "Bearer q-key"
    assert body["model"] == "q-model"
    assert body["response_format"] == {"type": "json_object"}
    prompt = body["messages"][0]["content"]
    assert prompt.startswith("hi") and '"type": "object"' in prompt and '"enum": ["a", "b"]' in prompt


def test_groq_without_a_schema_sends_the_prompt_unchanged():
    _, sent, _ = run(GROQ, [groq_reply("plain")])
    body = json.loads(sent[0].content)
    assert body["messages"] == [{"role": "user", "content": "hi"}]
    assert "response_format" not in body


def test_groq_cut_off_or_empty_answers_are_errors():
    with pytest.raises(LLMError, match="cut off"):
        run(GROQ, [groq_reply("half", reason="length")])
    with pytest.raises(LLMError, match="empty"):
        run(GROQ, [groq_reply("  ")])


def test_groq_refuses_images():
    with pytest.raises(LLMError, match="Images"):
        generate("hi", b"png", settings=GROQ)


def test_groq_retry_after_header_is_respected():
    limited = httpx.Response(429, headers={"retry-after": "7"}, json={"error": {"message": "slow"}})
    text, _, waits = run(GROQ, [limited, groq_reply("ok")])
    assert text == "ok" and waits == [8.0]


@pytest.mark.parametrize("settings, limited", [
    (GEMINI, httpx.Response(429, json={"error": {"message": "quota", "details": [
        {"retryDelay": "46029s"}]}})),
    (GROQ, httpx.Response(429, headers={"retry-after": "3600"}, json={"error": {"message": "quota"}})),
])
def test_a_daily_limit_fails_at_once_instead_of_retrying(settings, limited):
    with pytest.raises(LLMError, match="daily limit") as err:
        run(settings, [limited])
    assert "HTTP 429" in str(err.value)


def test_settings_pick_the_key_of_the_chosen_provider(monkeypatch):
    monkeypatch.setattr(llm, "load_dotenv", lambda: None)
    monkeypatch.setenv("LLM_PROVIDER", "Groq")
    monkeypatch.setenv("LLM_MODEL", "m")
    monkeypatch.setenv("GROQ_API_KEY", "q")
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    assert llm.load_settings() == Settings("q", "m", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "")
    with pytest.raises(LLMError, match="GROQ_API_KEY"):
        llm.load_settings()
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    with pytest.raises(LLMError, match="not supported"):
        llm.load_settings()


def test_groq_is_sent_temperature_zero_but_gemini_keeps_its_default():
    _, sent, _ = run(GROQ, [groq_reply("x")])
    assert json.loads(sent[0].content)["temperature"] == 0
    gemini_ok = httpx.Response(200, json={"candidates": [{"finishReason": "STOP",
                                                          "content": {"parts": [{"text": "x"}]}}]})
    _, sent, _ = run(GEMINI, [gemini_ok])
    assert "temperature" not in json.loads(sent[0].content)["generationConfig"]


def test_a_daily_limit_is_a_rate_limit_with_the_asked_wait():
    limited = httpx.Response(429, headers={"retry-after": "3600"}, json={"error": {"message": "quota"}})
    with pytest.raises(llm.RateLimited) as err:
        run(GROQ, [limited])
    assert err.value.retry_after == 3600


def test_per_minute_limits_that_never_clear_end_as_a_rate_limit():
    limited = httpx.Response(429, headers={"retry-after": "7"}, json={"error": {"message": "slow"}})
    with pytest.raises(llm.RateLimited) as err:
        run(GROQ, [limited] * llm.MAX_ATTEMPTS)
    assert err.value.retry_after == 7


def test_other_failures_are_not_called_rate_limits():
    broken = httpx.Response(500, json={"error": {"message": "oops"}})
    with pytest.raises(LLMError) as err:
        run(GROQ, [broken] * llm.MAX_ATTEMPTS)
    assert not isinstance(err.value, llm.RateLimited)
