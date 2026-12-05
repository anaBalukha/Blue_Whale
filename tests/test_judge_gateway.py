"""Offline tests for judge parsing and model selection."""

import importlib
from types import SimpleNamespace

import pytest

from src import llm

judge_module = importlib.import_module("evals.judge")


def test_valid_judgment():
    assert judge_module.parse_judgment(
        '{"score":0.9,"reason":"Supported by the source."}'
    ) == (0.9, "Supported by the source.")


@pytest.mark.parametrize("content", [
    "",
    "not JSON",
    '{"score":0.9}',
    '{"score":1.5,"reason":"invalid"}',
    '{"score":-0.1,"reason":"invalid"}',
    '{"score":true,"reason":"invalid"}',
    '{"score":"0.9","reason":"invalid"}',
    '{"score":NaN,"reason":"invalid"}',
    '{"score":0.9,"reason":""}',
    '{"score":0.9,"reason":null}',
    '{"score":0.9,"reason":"valid","extra":true}',
])
def test_malformed_judgment_fails_closed(content):
    score, reason = judge_module.parse_judgment(content)

    assert score == 0.0
    assert reason == "the judge's reply could not be read"


def test_judge_uses_independent_model_and_actual_sources(monkeypatch):
    calls = []

    def fake_complete(messages, tools, **kwargs):
        calls.append((messages, tools, kwargs))

        return {
            "content": (
                '{"score":0.8,'
                '"reason":"The source supports the answer."}'
            )
        }

    monkeypatch.setattr(
        judge_module, "complete_tools", fake_complete
    )

    monkeypatch.setattr(
        judge_module, "CHAT_MODEL", "google/test-answer"
    )

    monkeypatch.setattr(
        judge_module, "JUDGE_MODEL", "anthropic/test-judge"
    )

    score, reason = judge_module.judge(
        "Which interface?",
        "The MVP uses a terminal interface.",
        "The MVP is terminal-first.",
    )

    assert score == 0.8
    assert len(calls) == 1

    messages, tools, kwargs = calls[0]

    assert "The MVP uses a terminal interface." in (
        messages[0]["content"]
    )

    assert "The MVP is terminal-first." in (
        messages[0]["content"]
    )

    assert tools == []
    assert kwargs["model"] == "anthropic/test-judge"
    assert kwargs["timeout"] == 45
    assert kwargs["max_tokens"] == 2048
    assert kwargs["response_format"] == judge_module.JUDGE_RESPONSE_FORMAT


def test_same_model_family_is_rejected(monkeypatch):
    monkeypatch.setattr(
        judge_module, "CHAT_MODEL", "google/test-answer"
    )

    monkeypatch.setattr(
        judge_module, "JUDGE_MODEL", "google/test-judge"
    )

    with pytest.raises(ValueError, match="different model family"):
        judge_module.judge("Question", "Source", "Answer")


def test_gateway_supports_judge_without_tools(monkeypatch):
    requests = []
    usage = []

    def fake_create(**kwargs):
        requests.append(kwargs)

        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content='{"score":1,"reason":"Supported."}',
                        tool_calls=[],
                        model_extra={},
                    )
                )
            ]
        )

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=fake_create
            )
        )
    )

    monkeypatch.setattr(llm, "OFFLINE", False)

    monkeypatch.setattr(
        llm, "get_client", lambda: fake_client
    )

    monkeypatch.setattr(
        llm, "log_usage",
        lambda *args, **kwargs: usage.append(kwargs)
    )

    result = llm.complete_tools(
        [{"role": "user", "content": "Evaluate this answer."}],
        [],
        model="anthropic/test-judge",
        timeout=30,
        response_format=judge_module.JUDGE_RESPONSE_FORMAT,
        max_tokens=2048,
    )

    assert len(requests) == 1
    assert requests[0]["model"] == "anthropic/test-judge"
    assert requests[0]["timeout"] == 30
    assert requests[0]["max_tokens"] == 2048
    assert requests[0]["response_format"] == judge_module.JUDGE_RESPONSE_FORMAT
    assert "tools" not in requests[0]
    assert "tool_choice" not in requests[0]

    assert result["tool_calls"] == []
    assert len(usage) == 1
