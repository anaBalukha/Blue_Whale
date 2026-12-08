import pytest

from src import router
from src.act import act
from src.llm import ProviderUnavailable


FIRST, SECOND = router.CHAINS["chat"]


@pytest.fixture(autouse=True)
def isolated_router(monkeypatch, tmp_path):
    router.CACHE.clear()

    monkeypatch.setattr(
        router, "LOG", tmp_path / "router.jsonl"
    )

    yield

    router.CACHE.clear()


def test_actual_feature_uses_fallback(monkeypatch):
    attempts = []

    def fake_model(messages, tools, timeout, model):
        attempts.append(model)

        if model == FIRST:
            raise ProviderUnavailable(
                "Synthetic temporary failure",
                retryable=True,
            )

        return {
            "content": "Fallback response",
            "tool_calls": [],
        }

    monkeypatch.setattr(router, "one_call", fake_model)

    result = act("What does Blue Whale do?")

    assert result.status == "answered"
    assert result.text == "Fallback response"
    assert attempts == [FIRST, SECOND]
    assert router.summary()["answered_by_a_fallback"] == 1
    assert not router.CACHE


def test_actual_feature_returns_degraded_status(monkeypatch):
    attempts = []

    def unavailable(messages, tools, timeout, model):
        attempts.append(model)

        raise ProviderUnavailable(
            "Synthetic temporary failure",
            retryable=True,
        )

    monkeypatch.setattr(router, "one_call", unavailable)

    result = act("What does Blue Whale do?")

    assert result.status == "degraded"
    assert result.text == router.SORRY
    assert result.calls == []
    assert attempts == [FIRST, SECOND]
    assert not router.CACHE


def test_tool_conversation_keeps_selected_model(monkeypatch):
    attempts = []

    def fake_model(messages, tools, timeout, model):
        attempts.append(model)

        if len(attempts) == 1:
            raise ProviderUnavailable(
                "Primary unavailable",
                retryable=True,
            )

        if len(attempts) == 2:
            return {
                "content": None,
                "tool_calls": [{
                    "id": "synthetic-call",
                    "name": "synthetic_tool",
                    "arguments": "{}",
                }],
                "reasoning_details": [
                    {"type": "synthetic"}
                ],
            }

        assert messages[-1]["role"] == "tool"
        assert messages[-2]["reasoning_details"]

        return {
            "content": "Completed response",
            "tool_calls": [],
        }

    monkeypatch.setattr(router, "one_call", fake_model)

    monkeypatch.setattr(
        "src.act.call_tool",
        lambda *args: {
            "ok": True,
            "result": {"status": "synthetic"},
        },
    )

    result = act("Check a project decision.")

    assert result.status == "answered"
    assert attempts == [FIRST, SECOND, SECOND]
    assert len(result.calls) == 1
    assert not router.CACHE


def test_model_affinity_does_not_switch_providers(monkeypatch):
    attempts = []

    def unavailable(messages, tools, timeout, model):
        attempts.append(model)

        raise ProviderUnavailable(
            "Temporary failure",
            retryable=True,
        )

    result = router.complete(
        [{"role": "user", "content": "Synthetic question"}],
        call=unavailable,
        model_affinity=SECOND,
    )

    assert attempts == [SECOND]
    assert result["degraded"]


def test_public_cache_excludes_reasoning_metadata():
    attempts = []

    def fake_model(messages, tools, timeout, model):
        attempts.append(model)

        return {
            "content": "Public help response",
            "tool_calls": [],
            "reasoning_details": [
                {"text": "SyntheticReasoningMarker"}
            ],
            "usage": {"cost_usd": 0.0},
        }

    messages = [
        {"role": "user", "content": "Public product help"}
    ]

    first = router.complete(
        messages,
        call=fake_model,
        cache_public=True,
    )

    second = router.complete(
        messages,
        call=fake_model,
        cache_public=True,
    )

    assert first == second
    assert len(attempts) == 1
    assert "reasoning_details" not in first
    assert "SyntheticReasoningMarker" not in repr(router.CACHE)
