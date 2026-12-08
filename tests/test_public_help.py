import pytest

from src import router
from src.public_help import public_help


def test_public_help_repeat_uses_cache(monkeypatch, tmp_path):
    router.CACHE.clear()

    monkeypatch.setattr(
        router, "LOG", tmp_path / "router.jsonl"
    )

    calls = []

    def fake_model(messages, tools, timeout, model):
        calls.append(messages)

        assert not tools

        return {
            "content": "Blue Whale detects conversation drift.",
            "tool_calls": [],
            "usage": {"cost_usd": 0.0},
        }

    monkeypatch.setattr(router, "one_call", fake_model)

    try:
        assert public_help("overview") == public_help("overview")
        assert len(calls) == 1
        assert router.summary()["answered_from_cache"] == 1
    finally:
        router.CACHE.clear()


def test_arbitrary_private_question_is_rejected():
    with pytest.raises(ValueError):
        public_help("Synthetic private conversation")
