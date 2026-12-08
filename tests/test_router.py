import pytest

from src import router
from src.router import (
    CACHE, CHAINS, SORRY, complete, summary,
)
from src.llm import ProviderUnavailable


QUESTION = [
    {"role": "user", "content": "What does Blue Whale do?"}
]

FIRST, SECOND = CHAINS["chat"]


class Down(Exception):
    status_code = 503


class OurBug(Exception):
    status_code = 400


def models(down=(), error=Down):
    def call(messages, tools, timeout=None, model=None):
        call.calls.append(model)

        assert timeout == router.TIMEOUT_S

        if model in down:
            raise error("Synthetic provider failure")

        return {
            "content": f"answered by {model}",
            "tool_calls": [],
            "usage": {"cost_usd": 0.001},
        }

    call.calls = []

    return call


@pytest.fixture(autouse=True)
def clean(tmp_path, monkeypatch):
    CACHE.clear()

    monkeypatch.setattr(
        router, "LOG", tmp_path / "router.jsonl"
    )

    yield

    CACHE.clear()


# Three tests adapted from the official Lab 8 template.

def test_second_model_answers_when_first_is_down():
    call = models(down=[FIRST])

    result = complete(QUESTION, call=call)

    assert result["content"] == f"answered by {SECOND}"
    assert call.calls == [FIRST, SECOND]
    assert summary()["answered_by_a_fallback"] == 1


def test_everything_down_returns_degraded_sentence():
    call = models(down=CHAINS["chat"])

    result = complete(
        QUESTION, call=call, cache_public=True
    )

    assert result["content"] == SORRY
    assert result["degraded"] is True
    assert result["tool_calls"] == []
    assert not CACHE
    assert summary()["sorry_message"] == 1


def test_our_own_bug_is_raised_without_fallback():
    call = models(down=[FIRST], error=OurBug)

    with pytest.raises(OurBug):
        complete(QUESTION, call=call)

    assert call.calls == [FIRST]


# Additional Blue Whale safety tests.

def test_public_repeat_uses_cache():
    call = models()

    first = complete(
        QUESTION, call=call, cache_public=True
    )

    second = complete(
        QUESTION, call=call, cache_public=True
    )

    assert first == second
    assert call.calls == [FIRST]
    assert summary()["answered_from_cache"] == 1
    assert summary()["saved_by_cache_usd"] == 0.001


def test_private_request_never_cached():
    call = models()

    complete(QUESTION, call=call)
    complete(QUESTION, call=call)

    assert call.calls == [FIRST, FIRST]
    assert not CACHE


def test_tool_enabled_request_never_cached():
    call = models()

    for _ in range(2):
        complete(
            QUESTION,
            tools=[{"type": "function"}],
            call=call,
            cache_public=True,
        )

    assert call.calls == [FIRST, FIRST]
    assert not CACHE


def test_conversation_history_never_cached():
    call = models()

    messages = [
        {"role": "user", "content": "Private context"},
        {"role": "assistant", "content": "Understood"},
        *QUESTION,
    ]

    complete(messages, call=call, cache_public=True)
    complete(messages, call=call, cache_public=True)

    assert len(call.calls) == 2
    assert not CACHE


def test_expired_cache_entry_requires_fresh_call(monkeypatch):
    now = [0]

    monkeypatch.setattr(
        router, "_clock", lambda: now[0]
    )

    call = models()

    complete(QUESTION, call=call, cache_public=True)

    now[0] = router.CACHE_TTL_S

    complete(QUESTION, call=call, cache_public=True)

    assert call.calls == [FIRST, FIRST]


def test_cache_is_bounded(monkeypatch):
    monkeypatch.setattr(router, "CACHE_MAX", 2)

    call = models()

    for i in range(5):
        complete(
            [{"role": "user", "content": f"Public FAQ {i}"}],
            call=call,
            cache_public=True,
        )

    assert len(CACHE) == 2


def test_router_log_does_not_store_question():
    complete(QUESTION, call=models())

    log = router.LOG.read_text(encoding="utf-8")

    assert QUESTION[0]["content"] not in log


@pytest.mark.parametrize(
    "retryable",
    [True, False],
)
def test_sanitized_provider_error_classification(retryable):
    attempts = []

    def call(messages, tools, timeout=None, model=None):
        attempts.append(model)

        if model == FIRST:
            raise ProviderUnavailable(
                "Synthetic failure",
                retryable=retryable,
            )

        return {
            "content": "Fallback answer",
            "tool_calls": [],
        }

    if retryable:
        assert complete(QUESTION, call=call)["content"] == (
            "Fallback answer"
        )

        assert attempts == [FIRST, SECOND]

    else:
        with pytest.raises(ProviderUnavailable):
            complete(QUESTION, call=call)

        assert attempts == [FIRST]
