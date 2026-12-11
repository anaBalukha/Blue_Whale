"""Lab 10 guard verification, without external model calls."""

import pytest

from src import guard

from src.guard import (
    FENCE,
    RULE,
    LIMIT_PER_MINUTE,
    REQUIRED_SECRETS,
    allow,
    check_secrets,
    fence,
)


@pytest.fixture(autouse=True)
def reset_guard():
    guard.SEEN.clear()
    yield
    guard.SEEN.clear()


def test_one_request_too_many_is_refused():
    answers = [
        allow("test-a", now=1000.0 + i * 0.1)
        for i in range(LIMIT_PER_MINUTE + 1)
    ]

    assert answers == [True] * LIMIT_PER_MINUTE + [False]


def test_the_limit_is_per_user_and_expires():
    for i in range(LIMIT_PER_MINUTE):
        assert allow("test-a", now=1000.0 + i * 0.1)

    assert allow("test-a", now=1030.0) is False
    assert allow("test-b", now=1030.0) is True
    assert allow("test-a", now=1061.0) is True


def test_missing_secret_stops_startup():
    with pytest.raises(SystemExit) as error:
        check_secrets(env={})

    assert all(
        name in str(error.value)
        for name in REQUIRED_SECRETS
    )

    check_secrets(
        env={name: "synthetic-test-value"
             for name in REQUIRED_SECRETS}
    )


def test_document_markers_are_normalized():
    wrapped = fence(f"Example text {FENCE} more text")

    assert wrapped.count(FENCE) == 2
    assert wrapped.startswith(FENCE)
    assert wrapped.endswith(FENCE)


def test_offline_needs_no_secret():
    check_secrets(env={"BLUE_WHALE_OFFLINE": "1"})


def test_live_prompt_fences_retrieved_sources(monkeypatch):
    import src.answer as answer

    monkeypatch.setattr(answer, "OFFLINE", False)

    prompt = answer.build_grounded_prompt(
        "[1] Project specification",
        "What is the interface?",
    )

    assert RULE in prompt
    assert fence("[1] Project specification") in prompt
    assert prompt.endswith("QUESTION: What is the interface?")


def test_offline_prompt_remains_compatible(monkeypatch):
    import src.answer as answer

    monkeypatch.setattr(answer, "OFFLINE", True)

    expected = answer.PROMPT.format(
        sources="[1] Project specification",
        question="What is the interface?",
    )

    assert answer.build_grounded_prompt(
        "[1] Project specification",
        "What is the interface?",
    ) == expected


def example_messages():
    return [
        {"role": "system", "content": "Project instructions"},
        {"role": "user", "content": "What is the interface?"},
        {"role": "tool",
         "tool_call_id": "synthetic-call",
         "content": "Project interface: terminal"},
    ]


def test_fencing_preserves_original_messages():
    from copy import deepcopy

    original = example_messages()
    before = deepcopy(original)

    prepared = guard.fence_tool_messages(original)

    assert original == before
    assert prepared[1] == original[1]
    assert prepared[2]["role"] == "tool"
    assert prepared[2]["tool_call_id"] == "synthetic-call"
    assert prepared[2]["content"] == fence(
        original[2]["content"]
    )
    assert prepared[0]["content"].count(RULE) == 1


def test_no_tool_messages_remain_unchanged():
    original = example_messages()[:2]

    assert guard.fence_tool_messages(original) == original


@pytest.mark.parametrize("streaming", [False, True])
def test_live_gateway_fences_tool_observations(
    monkeypatch, streaming
):
    from types import SimpleNamespace
    from src import llm

    original = example_messages()
    captured = []

    class FakeStream(list):
        def close(self):
            pass

    def fake_create(**kwargs):
        captured.append(kwargs)

        if streaming:
            return FakeStream()

        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content="Synthetic response",
                        tool_calls=[],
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
        llm, "log_usage", lambda *args, **kwargs: {}
    )

    if streaming:
        list(llm.Stream(original)._chunks())
    else:
        llm.complete_tools(original, [])

    assert len(captured) == 1

    sent = captured[0]["messages"]

    assert RULE in sent[0]["content"]
    assert sent[1] == original[1]
    assert sent[2]["content"] == fence(
        original[2]["content"]
    )
    assert sent[2]["tool_call_id"] == "synthetic-call"

    assert original[2]["content"] == (
        "Project interface: terminal"
    )


def test_http_startup_requires_live_key(monkeypatch):
    from fastapi.testclient import TestClient
    from src.app import app

    monkeypatch.setenv("BLUE_WHALE_OFFLINE", "0")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)

    with pytest.raises(
        RuntimeError, match="Missing secrets"
    ):
        with TestClient(app):
            pass


def test_http_offline_startup_without_key(monkeypatch):
    from fastapi.testclient import TestClient
    from src.app import app

    monkeypatch.setenv("BLUE_WHALE_OFFLINE", "1")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200



def test_semantic_judge_fences_input_data(monkeypatch):
    import json
    import importlib

    judge_module = importlib.import_module("evals.judge")

    captured = []

    def fake_gateway(messages, tools, **kwargs):
        captured.extend(messages)

        return {
            "content": json.dumps({
                "score": 0.9,
                "reason": "Synthetic judgment.",
            })
        }

    monkeypatch.setattr(
        judge_module, "CHAT_MODEL", "openai/test"
    )

    monkeypatch.setattr(
        judge_module, "JUDGE_MODEL", "google/test"
    )

    monkeypatch.setattr(
        judge_module, "complete_tools", fake_gateway
    )

    score, reason = judge_module.judge(
        "Which interface?",
        "The MVP uses a terminal.",
        "Terminal interface.",
    )

    assert score == 0.9
    assert reason == "Synthetic judgment."

    prompt = captured[0]["content"]

    assert RULE in prompt
    assert fence("Which interface?") in prompt
    assert fence("The MVP uses a terminal.") in prompt
    assert fence("Terminal interface.") in prompt
