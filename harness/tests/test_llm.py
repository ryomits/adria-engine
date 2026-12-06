import io
import json

import pytest

from adria_harness import llm as llm_module
from adria_harness.config import LLMConfig
from adria_harness.llm import OllamaClient


class FakeOllama:
    """Stands in for urllib.request.urlopen: records requests, answers from a script."""

    def __init__(self, chat_lines=(), ps_models=()):
        self.chat_lines = list(chat_lines)
        self.ps_models = list(ps_models)
        self.bodies: list[dict] = []

    def __call__(self, req, timeout=None):
        url = req if isinstance(req, str) else req.full_url
        if url.endswith("/api/ps"):
            return io.BytesIO(json.dumps({"models": self.ps_models}).encode())
        self.bodies.append(json.loads(req.data))
        if self.bodies[-1]["stream"]:
            return io.BytesIO(b"".join(json.dumps(d).encode() + b"\n" for d in self.chat_lines))
        return io.BytesIO(json.dumps(self.chat_lines[-1]).encode())


@pytest.fixture
def ollama(monkeypatch):
    def install(**kwargs):
        fake = FakeOllama(**kwargs)
        monkeypatch.setattr(llm_module.urllib.request, "urlopen", fake)
        return fake
    return install


def test_replies_do_not_think_by_default(ollama):
    fake = ollama(chat_lines=[{"message": {"content": "うん。"}, "done": True}])
    list(OllamaClient(LLMConfig()).chat_stream([]))
    assert fake.bodies[0]["think"] is False


def test_the_configured_thinking_is_sent_for_replies(ollama):
    fake = ollama(chat_lines=[{"message": {"content": "うん。"}, "done": True}])
    list(OllamaClient(LLMConfig(think=True, summary_think="low")).chat_stream([]))
    assert fake.bodies[0]["think"] is True


def test_summaries_use_their_own_thinking_setting(ollama):
    fake = ollama(chat_lines=[{"message": {"content": "{}"}, "done": True}])
    OllamaClient(LLMConfig(think=True, summary_think="low")).chat([])
    assert fake.bodies[0]["think"] == "low"


def test_reasoning_is_never_yielded_as_reply_text(ollama):
    ollama(chat_lines=[
        {"message": {"thinking": "The user is tired."}},
        {"message": {"thinking": " Be kind."}},
        {"message": {"content": "おつかれさま。"}},
        {"message": {"content": "ゆっくりしてね。"}, "done": True},
    ])
    chunks = list(OllamaClient(LLMConfig(think=True)).chat_stream([]))
    assert "".join(chunks) == "おつかれさま。ゆっくりしてね。"


@pytest.mark.parametrize("configured, listed", [
    ("qwen3.8", "qwen3.8:latest"),
    ("qwen3.8:latest", "qwen3.8:latest"),
    ("qwen3:30b-a3b-instruct-2507-q4_K_M", "qwen3:30b-a3b-instruct-2507-q4_K_M"),
    ("hf.co/someone/model-GGUF:Q4_K_M", "hf.co/someone/model-GGUF:Q4_K_M"),
])
def test_a_loaded_model_is_found_with_or_without_its_tag(ollama, configured, listed):
    ollama(ps_models=[{"name": listed, "model": listed}])
    assert OllamaClient(LLMConfig(model=configured)).is_loaded()


@pytest.mark.parametrize("configured, listed", [
    ("qwen3.8", "qwen3.8:27b-q8_0"),
    ("qwen3.8:27b-q8_0", "qwen3.8:latest"),
    ("qwen3", "qwen3:30b-a3b-instruct-2507-q4_K_M"),
])
def test_another_tag_of_the_model_is_not_the_loaded_model(ollama, configured, listed):
    ollama(ps_models=[{"name": listed, "model": listed}])
    assert not OllamaClient(LLMConfig(model=configured)).is_loaded()
