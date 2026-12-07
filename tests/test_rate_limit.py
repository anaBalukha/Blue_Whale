"""Regression tests for HTTP resource exhaustion protection."""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from src.app import app
from src.rate_limit import RequestLimiter


@pytest.fixture
def isolated_limiter():
    previous = getattr(app.state, "request_limiter", None)

    def install(limiter):
        app.state.request_limiter = limiter
        return limiter

    try:
        yield install
    finally:
        app.state.request_limiter = (
            previous if previous is not None
            else RequestLimiter()
        )


def test_requests_within_budget_are_allowed():
    limiter = RequestLimiter(
        limit=10,
        window=60,
        clock=lambda: 0,
    )

    for _ in range(10):
        assert limiter.admit() == (True, 0)


def test_excess_request_is_rejected():
    limiter = RequestLimiter(
        limit=2,
        window=60,
        clock=lambda: 0,
    )

    assert limiter.admit()[0]
    assert limiter.admit()[0]

    assert limiter.admit() == (False, 60)


def test_budget_recovers_after_expiration():
    now = [0]

    limiter = RequestLimiter(
        limit=2,
        window=60,
        clock=lambda: now[0],
    )

    limiter.admit()
    limiter.admit()

    now[0] = 59

    assert limiter.admit() == (False, 1)

    now[0] = 60

    assert limiter.admit() == (True, 0)


def test_rejected_requests_do_not_extend_window():
    now = [0]

    limiter = RequestLimiter(
        limit=1,
        window=60,
        clock=lambda: now[0],
    )

    limiter.admit()

    for second in range(1, 60):
        now[0] = second

        assert not limiter.admit()[0]

    now[0] = 60

    assert limiter.admit()[0]


def test_flooding_stops_before_model_boundary(monkeypatch, isolated_limiter):
    limiter = RequestLimiter(clock=lambda: 0)

    isolated_limiter(limiter)

    calls = []

    def fake_act(question, caller=None):
        calls.append(question)

        return SimpleNamespace(
            to_dict=lambda: {
                "status": "answered",
                "text": "Synthetic response",
                "calls": [],
            }
        )

    monkeypatch.setattr("src.app.act", fake_act)

    with TestClient(app) as client:
        responses = [
            client.post(
                "/act",
                json={"question": "Which interface?"},
            )
            for _ in range(12)
        ]

    assert [r.status_code for r in responses] == (
        [200] * 10 + [429] * 2
    )

    assert len(calls) == 10

    assert responses[-1].headers["Retry-After"] == "60"

    assert responses[-1].json()["error"]["code"] == (
        "RATE_LIMITED"
    )


def test_caller_identity_cannot_reset_budget(monkeypatch, isolated_limiter):
    isolated_limiter(RequestLimiter(limit=1, clock=lambda: 0))

    monkeypatch.setattr(
        "src.app.act",
        lambda *args, **kwargs: SimpleNamespace(
            to_dict=lambda: {"status": "answered"}
        ),
    )

    with TestClient(app) as client:
        first = client.post(
            "/act",
            json={"question": "Which interface?"},
            headers={"X-Caller-Id": "SyntheticAlice"},
        )

        second = client.post(
            "/act",
            json={"question": "Which interface?"},
            headers={"X-Caller-Id": "SyntheticBob"},
        )

    assert first.status_code == 200
    assert second.status_code == 429


def test_chat_and_act_share_budget(monkeypatch, isolated_limiter):
    isolated_limiter(RequestLimiter(limit=1, clock=lambda: 0))

    monkeypatch.setattr(
        "src.app.act",
        lambda *args, **kwargs: SimpleNamespace(
            to_dict=lambda: {"status": "answered"}
        ),
    )

    def forbidden_chat(*args, **kwargs):
        raise AssertionError(
            "Rate-limited chat reached its endpoint"
        )

    monkeypatch.setattr(
        "src.app.chat_turn",
        forbidden_chat,
    )

    with TestClient(app) as client:
        first = client.post(
            "/act",
            json={"question": "Which interface?"},
        )

        second = client.post(
            "/chat",
            json={"question": "Which interface?"},
        )

        health = client.get("/health")

    assert first.status_code == 200
    assert second.status_code == 429
    assert health.status_code == 200
