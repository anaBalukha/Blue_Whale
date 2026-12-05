"""Provider failure and request-budget regression tests."""

from types import SimpleNamespace

import httpx
import pytest

from openai import (
    RateLimitError,
    APIConnectionError,
    APITimeoutError,
)

from src import llm


MARKER = "SyntheticPrivateProviderError987"

REQUEST = httpx.Request(
    "POST",
    "https://provider.invalid/chat",
)


def rate_limit():
    return RateLimitError(
        MARKER,
        response=httpx.Response(
            429,
            request=REQUEST,
        ),
        body=None,
    )


@pytest.mark.parametrize(
    "failure,expected",
    [
        (
            rate_limit(),
            "rate limit reached",
        ),
        (
            APIConnectionError(
                message=MARKER,
                request=REQUEST,
            ),
            "connection unavailable",
        ),
        (
            APITimeoutError(request=REQUEST),
            "request timed out",
        ),
    ],
)
def test_provider_error_is_sanitized(
    failure, expected
):
    calls = []

    def broken(**kwargs):
        calls.append(1)
        raise failure

    with pytest.raises(llm.ProviderUnavailable) as error:
        llm.provider_call(broken)

    assert expected in str(error.value)
    assert MARKER not in str(error.value)
    assert error.value.__suppress_context__
    assert len(calls) == 1


@pytest.mark.parametrize(
    "operation",
    ["grounded_answer", "embedding", "tool_calling"],
)
def test_gateway_propagates_safe_failure(
    operation, monkeypatch
):
    monkeypatch.setattr(llm, "OFFLINE", False)

    def broken(**kwargs):
        raise rate_limit()

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=broken,
            ),
        ),
        embeddings=SimpleNamespace(
            create=broken,
        ),
    )

    monkeypatch.setattr(
        llm,
        "_client",
        fake_client,
    )

    with pytest.raises(llm.ProviderUnavailable) as error:
        if operation == "grounded_answer":
            llm.complete_json("Synthetic question")

        elif operation == "embedding":
            llm.embed(["Synthetic text"])

        else:
            llm.complete_tools(
                [{"role": "user", "content": "Test"}],
                [],
            )

    assert MARKER not in str(error.value)
    assert "rate limit" in str(error.value)


def test_provider_client_has_bounded_configuration(
    monkeypatch
):
    captured = {}

    def fake_client(**kwargs):
        captured.update(kwargs)
        return SimpleNamespace()

    monkeypatch.setattr(llm, "_client", None)
    monkeypatch.setattr(llm, "OpenAI", fake_client)

    monkeypatch.setenv(
        "OPENROUTER_API_KEY",
        "synthetic-test-key-not-real",
    )

    llm.get_client()

    assert captured["timeout"] == 45
    assert captured["max_retries"] == 0
