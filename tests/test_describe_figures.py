"""Stage 2 tests. No real LLM calls: the model is replaced with a fake."""

import json

import httpx
import pytest

from app.llm import LLMError, Settings, generate
from ingest.describe_figures import describe_figures

SETTINGS = Settings("test-key", "test-model")


@pytest.fixture
def book(tmp_path):
    blocks = []
    for n in (1, 2):
        image = tmp_path / f"fig{n}.png"
        image.write_bytes(b"png-%d" % n)
        blocks.append({"type": "figure", "label": f"Figure {n}", "caption": f"caption {n}",
                       "section": "1.1 S", "page": n, "image": image.as_posix(),
                       "figure_text": ["word"]})
    path = tmp_path / "book.json"
    path.write_text(json.dumps({"blocks": blocks}), encoding="utf-8")
    return path


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_saves_description_with_caption_and_model(book, tmp_path):
    out = tmp_path / "out.json"
    assert describe_figures(book, out, "m1", lambda prompt, png: "seen " + png.decode()) == []
    first = read(out)[0]
    assert (first["label"], first["caption"], first["page"], first["model"]) == ("Figure 1", "caption 1", 1, "m1")
    assert first["description"] == "seen png-1"


def test_keeps_hand_edits_unless_asked(book, tmp_path):
    out = tmp_path / "out.json"
    describe_figures(book, out, "m1", lambda *a: "old")
    describe_figures(book, out, "m2", lambda *a: "new")
    assert [e["description"] for e in read(out)] == ["old", "old"]
    describe_figures(book, out, "m2", lambda *a: "new", only="Figure 2")
    assert [e["description"] for e in read(out)] == ["old", "new"]


def test_one_failure_keeps_the_others_and_can_be_resumed(book, tmp_path):
    out = tmp_path / "out.json"

    def flaky(prompt, png):
        if png == b"png-1":
            raise LLMError("rate limit")
        return "ok"

    assert describe_figures(book, out, "m1", flaky) == ["Figure 1"]
    assert [e["label"] for e in read(out)] == ["Figure 2"]
    assert describe_figures(book, out, "m1", lambda *a: "ok") == []
    assert [e["label"] for e in read(out)] == ["Figure 1", "Figure 2"]  # book order


def answer(text, reason="STOP"):
    return httpx.Response(200, json={"candidates": [{"finishReason": reason,
                                                    "content": {"parts": [{"text": text}]}}]})


def call(responses, **kw):
    queue = iter(responses)
    client = httpx.Client(transport=httpx.MockTransport(lambda request: next(queue)))
    return generate("hi", settings=SETTINGS, client=client, sleep=lambda s: None, **kw)


def test_llm_retries_a_rate_limit():
    assert call([httpx.Response(429, json={"error": {"message": "slow down"}}), answer("hello")]) == "hello"


def test_llm_does_not_retry_a_bad_request():
    with pytest.raises(LLMError, match="HTTP 400"):
        call([httpx.Response(400, json={"error": {"message": "bad key"}})])


def test_llm_rejects_a_cut_off_answer():
    with pytest.raises(LLMError, match="cut off"):
        call([answer("half a", reason="MAX_TOKENS")])
