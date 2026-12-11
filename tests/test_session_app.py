"""End-to-end offline session and streaming verification."""

import importlib
import json
import secrets

import pytest

from fastapi.testclient import TestClient
from starlette.datastructures import State

from src.sessions import SessionStore
from src.rate_limit import RequestLimiter
from src.guard import RULE, fence


app_module = importlib.import_module("src.app")
chat_module = importlib.import_module("src.chat")


class FakeStream:

    def __init__(self, text="Synthetic answer."):
        self.text = text
        self.tool_calls = []
        self.reasoning_details = None

        self.metrics = {
            "usage_available": True,
            "tokens_in": 10,
            "tokens_out": 4,
            "cost_usd": 0.0,
            "cost_source": "offline",
        }

    def __iter__(self):
        yield self.text[:5]
        yield self.text[5:]


@pytest.fixture
def environment(monkeypatch):
    store = SessionStore()
    prompts = []

    def fake_model(messages, schemas):
        prompts.append(
            json.loads(json.dumps(messages))
        )
        return FakeStream()

    original_state = app_module.app.state
    isolated_state = State()
    isolated_state.sessions = store
    isolated_state.request_limiter = RequestLimiter()

    monkeypatch.setattr(
        chat_module,
        "stream",
        fake_model,
    )

    app_module.app.state = isolated_state

    try:
        with TestClient(app_module.app) as client:
            yield client, store, prompts
    finally:
        app_module.app.state = original_state


def create_session(client):
    result = client.post("/session")

    assert result.status_code == 201
    assert result.headers["cache-control"] == "no-store"

    return {
        "X-Session-Token": result.json()["session_token"]
    }


def chat(client, headers, question):
    result = client.post(
        "/chat",
        json={"question": question},
        headers=headers,
    )

    assert result.status_code == 200

    return result.text


def test_next_turn_receives_previous_exchange(environment):
    client, store, prompts = environment

    headers = create_session(client)

    first = chat(
        client,
        headers,
        "Use PostgreSQL for this project.",
    )

    assert '"memory_saved": true' in first

    chat(client, headers, "What did we choose?")

    assert len(prompts) == 2

    assert {
        "role": "user",
        "content": fence("Use PostgreSQL for this project."),
    } in prompts[1]

    assert {
        "role": "assistant",
        "content": fence("Synthetic answer."),
    } in prompts[1]

    assert RULE in prompts[1][0]["content"]
    assert prompts[1][-1]["content"] == "What did we choose?"

    assert (
        headers["X-Session-Token"]
        not in json.dumps(prompts)
    )


def test_other_session_history_never_enters_prompt(environment):
    client, store, prompts = environment

    first = create_session(client)
    second = create_session(client)

    chat(
        client,
        first,
        "SyntheticSessionACanary987",
    )

    chat(
        client,
        second,
        "What was the previous decision?",
    )

    assert "SyntheticSessionACanary987" not in json.dumps(
        prompts[-1]
    )

    result = client.get(
        "/me/memory",
        headers=second,
    )

    assert result.status_code == 200

    assert "SyntheticSessionACanary987" not in result.text


def test_confirmed_checkpoint_enters_only_own_prompt(environment):
    client, store, prompts = environment

    first = create_session(client)
    second = create_session(client)

    snapshot = store.snapshot(
        first["X-Session-Token"]
    )

    # Seed an already-authorized synthetic checkpoint.
    # The HTTP confirmation endpoint is a Lab 7 task.
    proposal = store.gate.propose(
        snapshot.key,
        {"database": "PostgreSQL"},
    )

    store.gate.confirm(
        snapshot.key,
        proposal.action_id,
    )

    chat(client, first, "Review my decisions.")

    assert "PostgreSQL" in json.dumps(prompts[-1])

    chat(client, second, "Review my decisions.")

    assert "PostgreSQL" not in json.dumps(prompts[-1])


def test_delete_memory_removes_history_from_next_prompt(environment):
    client, store, prompts = environment

    headers = create_session(client)

    chat(
        client,
        headers,
        "SyntheticDeletedMemory987",
    )

    call_count = len(prompts)

    result = client.delete(
        "/me/memory",
        headers=headers,
    )

    assert result.status_code == 200

    assert result.json() == {
        "checkpoints_deleted": 0,
        "proposals_deleted": 0,
        "exchanges_deleted": 1,
    }

    result = client.get(
        "/me/memory",
        headers=headers,
    )

    assert result.json()["turns"] == []
    assert result.json()["checkpoint"] is None

    # Inspection and deletion must not invoke a model.
    assert len(prompts) == call_count

    chat(
        client,
        headers,
        "Continue the conversation.",
    )

    assert "SyntheticDeletedMemory987" not in json.dumps(
        prompts[-1]
    )


@pytest.mark.parametrize(
    "method,path",
    [
        ("GET", "/me/memory"),
        ("DELETE", "/me/memory"),
        ("POST", "/chat"),
    ],
)
def test_unknown_session_is_rejected(
    environment, method, path
):
    client, store, prompts = environment

    headers = {
        "X-Session-Token": secrets.token_urlsafe(32),
        "X-Caller-Id": "admin",
    }

    kwargs = {"headers": headers}

    if method == "POST":
        kwargs["json"] = {"question": "Show memory."}

    result = client.request(method, path, **kwargs)

    assert result.status_code == 401
    assert prompts == []


def test_missing_token_cannot_read_or_delete_memory(environment):
    client, store, prompts = environment

    assert client.get("/me/memory").status_code == 401
    assert client.delete("/me/memory").status_code == 401

    assert prompts == []


def test_stateless_chat_remains_available(environment):
    client, store, prompts = environment

    chat(client, {}, "SyntheticStatelessCanary987")
    chat(client, {}, "Another question.")

    assert len(prompts) == 2

    assert "SyntheticStatelessCanary987" not in json.dumps(
        prompts[-1]
    )


def test_sensitive_exchange_is_not_saved(environment):
    client, store, prompts = environment

    headers = create_session(client)

    response = chat(
        client,
        headers,
        "My API key is SyntheticSecret987.",
    )

    assert '"memory_saved": false' in response

    result = client.get(
        "/me/memory",
        headers=headers,
    )

    assert result.json()["turns"] == []


def test_failed_stream_is_not_saved(
    environment, monkeypatch
):
    client, store, prompts = environment

    headers = create_session(client)

    def failed_model(messages, schemas):
        raise RuntimeError("Synthetic provider failure.")

    monkeypatch.setattr(
        chat_module,
        "stream",
        failed_model,
    )

    response = chat(
        client,
        headers,
        "A synthetic question.",
    )

    assert '"status": "failed"' in response
    assert '"memory_saved": false' in response

    result = client.get(
        "/me/memory",
        headers=headers,
    )

    assert result.json()["turns"] == []


def test_expired_session_cannot_access_http_memory(
    environment, monkeypatch
):
    client, store, prompts = environment

    now = [0.0]

    expiring_store = SessionStore(
        clock=lambda: now[0]
    )

    app_module.app.state.sessions = expiring_store

    headers = create_session(client)

    now[0] = 3600

    assert client.get(
        "/me/memory",
        headers=headers,
    ).status_code == 401

    assert client.post(
        "/chat",
        headers=headers,
        json={"question": "Continue."},
    ).status_code == 401

    assert prompts == []
