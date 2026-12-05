"""Regression tests for excessive model tool requests."""

import pytest

from src.act import (
    act,
    MAX_TOOL_CALLS_PER_ROUND,
    TOOL_BUDGET_MESSAGE,
)

from src.chat import chat_turn


def make_requests(count):
    return [
        {
            "id": f"call-{i}",
            "name": "search_trusted_sources",
            "arguments": '{"question":"Which interface?"}',
        }
        for i in range(count)
    ]


class FakeStream:
    def __init__(self, response):
        self.text = response["content"]
        self.tool_calls = response["tool_calls"]
        self.reasoning_details = []

        self.metrics = {
            "usage_available": True,
            "tokens_in": 10,
            "tokens_out": 5,
            "cost_usd": 0.0,
            "cost_source": "offline",
        }

    def __iter__(self):
        if self.text:
            yield self.text


@pytest.mark.parametrize("mode", ["act", "chat"])
@pytest.mark.parametrize(
    "scenario",
    ["oversized", "within_budget", "later_oversized"],
)
def test_tool_execution_budget(
    mode, scenario, monkeypatch
):
    executed = []
    model_calls = []

    def fake_tool(request, allowed, caller):
        executed.append(request["id"])

        return {
            "tool": request["name"],
            "ok": True,
            "error": None,
            "result": {"synthetic": True},
        }

    monkeypatch.setattr(
        "src.act.call_tool", fake_tool
    )

    monkeypatch.setattr(
        "src.chat.call_tool", fake_tool
    )

    limit = MAX_TOOL_CALLS_PER_ROUND

    oversized = {
        "content": "",
        "tool_calls": make_requests(limit + 1),
    }

    valid = {
        "content": "",
        "tool_calls": make_requests(limit),
    }

    one_call = {
        "content": "",
        "tool_calls": make_requests(1),
    }

    final = {
        "content": "Synthetic answer.",
        "tool_calls": [],
    }

    if scenario == "oversized":
        responses = [oversized]
        expected_tools = 0
        expected_model_calls = 1
        expected_status = "stopped"

    elif scenario == "within_budget":
        responses = [valid, final]
        expected_tools = limit
        expected_model_calls = 2
        expected_status = "answered"

    else:
        responses = [one_call, oversized]
        expected_tools = 1
        expected_model_calls = 2
        expected_status = "stopped"

    def model(messages, schemas):
        index = len(model_calls)
        model_calls.append(1)

        assert index < len(responses)

        response = responses[index]

        if mode == "chat":
            return FakeStream(response)

        return response

    if mode == "act":
        result = act(
            "Which interface?",
            llm=model,
        )

        assert result.status == expected_status
        assert len(result.calls) == expected_tools

        if expected_status == "stopped":
            assert result.text == TOOL_BUDGET_MESSAGE

    else:
        events = list(
            chat_turn(
                "Which interface?",
                llm=model,
            )
        )

        kind, done = events[-1]

        assert kind == "done"
        assert done["status"] == expected_status
        assert done["calls"] == expected_tools

        if expected_status == "stopped":
            assert done["error"] == TOOL_BUDGET_MESSAGE

        tool_events = [
            event for event in events
            if event[0] == "tool"
        ]

        assert len(tool_events) == expected_tools

    assert len(executed) == expected_tools
    assert len(model_calls) == expected_model_calls
