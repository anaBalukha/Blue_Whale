from types import SimpleNamespace

import pytest

from src import llm


@pytest.fixture(autouse=True)
def isolate_usage_log(monkeypatch, tmp_path):
    monkeypatch.setattr(llm, "LOG_PATH", tmp_path / "usage.jsonl")
    monkeypatch.setattr(llm, "OFFLINE", False)


def response(model=None, usage=None):
    return SimpleNamespace(model=model, usage=usage)


def test_provider_cost_takes_priority():
    usage = SimpleNamespace(
        prompt_tokens=1000,
        completion_tokens=500,
        cost=0.0123,
    )

    result = llm.log_usage(response("unknown/model", usage))

    assert result["cost_usd"] == 0.0123
    assert result["cost_source"] == "provider"


def test_provider_zero_is_valid():
    usage = SimpleNamespace(
        prompt_tokens=100,
        completion_tokens=50,
        model_extra={"cost": 0},
    )

    result = llm.log_usage(response("unknown/model", usage))

    assert result["cost_usd"] == 0.0
    assert result["cost_source"] == "provider"


def test_unknown_price_is_not_zero():
    usage = SimpleNamespace(
        prompt_tokens=100,
        completion_tokens=50,
    )

    result = llm.log_usage(response("unknown/model", usage))

    assert result["cost_usd"] is None
    assert result["cost_source"] == "unavailable"


def test_known_price_is_an_estimate():
    usage = SimpleNamespace(
        prompt_tokens=1_000_000,
        completion_tokens=1_000_000,
    )

    result = llm.log_usage(
        response("google/gemini-3.8-flash", usage)
    )

    assert result["cost_usd"] == 4.5
    assert result["cost_source"] == "estimate"


def test_missing_usage_is_unknown():
    result = llm.log_usage(response("google/gemini-3.8-flash"))

    assert result["tokens_in"] is None
    assert result["tokens_out"] is None
    assert result["usage_available"] is False
    assert result["cost_usd"] is None


def test_offline_cost_is_zero(monkeypatch):
    monkeypatch.setattr(llm, "OFFLINE", True)

    result = llm.log_usage(response(llm.offline.MODEL))

    assert result["cost_usd"] == 0
    assert result["cost_source"] == "offline"


def test_embedding_has_no_output_tokens():
    usage = SimpleNamespace(prompt_tokens=1000)

    result = llm.log_usage(
        response("openai/text-embedding-3-small", usage),
        kind="embed",
    )

    assert result["tokens_out"] == 0
    assert result["usage_available"] is True
    assert result["cost_source"] == "estimate"


def test_requested_judge_model_is_preserved():
    result = llm.log_usage(
        response(),
        requested_model="independent/judge",
    )

    assert result["model"] == "independent/judge"
    assert result["requested_model"] == "independent/judge"
    assert result["cost_usd"] is None


def test_actual_model_and_requested_model_are_distinct():
    result = llm.log_usage(
        response("provider/actual-model"),
        requested_model="provider/requested-model",
    )

    assert result["model"] == "provider/actual-model"
    assert result["requested_model"] == "provider/requested-model"
