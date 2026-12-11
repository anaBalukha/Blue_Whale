"""Offline supervised planning and HTTP confirmation tests."""

import importlib
import json

import pytest

from fastapi.testclient import TestClient
from starlette.datastructures import State

from src import planner
from src.sessions import SessionStore, SessionError
from src.rate_limit import RequestLimiter
from src.tools import TOOLS


app_module = importlib.import_module("src.app")


def tool_response(name, arguments):
    return {
        "content": None,
        "tool_calls": [{
            "id": "synthetic-call",
            "name": name,
            "arguments": json.dumps(arguments),
        }],
    }


@pytest.fixture
def environment(monkeypatch, tmp_path):
    store = SessionStore()
    prompts = []

    monkeypatch.setenv(
        "BLUE_WHALE_TOOL_LOG",
        str(tmp_path / "tools.jsonl"),
    )

    original_state = app_module.app.state
    isolated_state = State()
    isolated_state.sessions = store
    isolated_state.request_limiter = RequestLimiter()

    def model(messages, schemas):
        prompts.append(
            json.loads(json.dumps(messages))
        )

        return tool_response(
            planner.NEEDS_YES,
            {"changes": {"database": "PostgreSQL"}},
        )

    monkeypatch.setattr(
        planner.router,
        "LOG",
        tmp_path / "router.jsonl",
    )

    monkeypatch.setattr(
        planner.router,
        "one_call",
        lambda messages, schemas, **kwargs:
            model(messages, schemas),
    )

    app_module.app.state = isolated_state

    try:
        with TestClient(app_module.app) as client:
            yield client, store, prompts
    finally:
        app_module.app.state = original_state


def session(client):
    response = client.post("/session")

    assert response.status_code == 201

    return {
        "X-Session-Token":
            response.json()["session_token"]
    }


def plan(client, headers):
    response = client.post(
        "/plan",
        headers=headers,
        json={"goal": "Use PostgreSQL for this project."},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "needs_confirmation"

    return response.json()["proposals"][0]


def confirm(client, headers, action_id):
    response = client.post(
        "/plan/confirm",
        headers=headers,
        json={"action_ids": [action_id]},
    )

    assert response.status_code == 200

    return response.json()


def test_no_change_before_confirmation_and_no_replay(environment):
    client, store, prompts = environment

    headers = session(client)
    token = headers["X-Session-Token"]

    proposal = plan(client, headers)

    assert store.inspect(token)["checkpoint"] is None

    assert proposal["previous_decisions"] == {}

    assert proposal["proposed_decisions"] == {
        "database": "PostgreSQL"
    }

    count = len(prompts)

    result = confirm(
        client, headers, proposal["action_id"]
    )

    assert result["applied"] == 1

    assert result["checkpoint"]["version"] == 1

    assert store.inspect(token)["checkpoint"] == {
        "version": 1,
        "decisions": {"database": "PostgreSQL"},
    }

    repeated = confirm(
        client, headers, proposal["action_id"]
    )

    assert repeated["applied"] == 0

    assert store.inspect(token)["checkpoint"]["version"] == 1

    assert len(prompts) == count


def test_other_session_cannot_confirm(environment):
    client, store, prompts = environment

    first = session(client)
    second = session(client)

    proposal = plan(client, first)

    rejected = confirm(
        client, second, proposal["action_id"]
    )

    assert rejected["applied"] == 0

    assert store.inspect(
        second["X-Session-Token"]
    )["checkpoint"] is None

    assert confirm(
        client, first, proposal["action_id"]
    )["applied"] == 1


def test_delete_invalidates_pending_proposal(environment):
    client, store, prompts = environment

    headers = session(client)

    proposal = plan(client, headers)

    result = client.delete(
        "/me/memory",
        headers=headers,
    )

    assert result.status_code == 200
    assert result.json()["proposals_deleted"] == 1

    assert confirm(
        client, headers, proposal["action_id"]
    )["applied"] == 0

    assert store.inspect(
        headers["X-Session-Token"]
    )["checkpoint"] is None


def test_confirmation_rejects_new_arguments(environment):
    client, store, prompts = environment

    headers = session(client)
    proposal = plan(client, headers)

    response = client.post(
        "/plan/confirm",
        headers=headers,
        json={
            "action_ids": [proposal["action_id"]],
            "decisions": {"database": "MongoDB"},
        },
    )

    assert response.status_code == 422

    assert store.inspect(
        headers["X-Session-Token"]
    )["checkpoint"] is None


def test_planner_never_exposes_identity(environment):
    client, store, prompts = environment

    headers = session(client)
    plan(client, headers)

    token = headers["X-Session-Token"]
    key = store.snapshot(token).key

    serialized = json.dumps(prompts)

    assert token not in serialized
    assert key not in serialized

    assert planner.NEEDS_YES not in TOOLS


def test_never_finishing_model_stops_after_four_steps(
    tmp_path, monkeypatch
):
    monkeypatch.setenv(
        "BLUE_WHALE_TOOL_LOG",
        str(tmp_path / "tools.jsonl"),
    )

    store = SessionStore()
    token = store.create()
    calls = []

    def model(messages, schemas):
        calls.append(1)

        return tool_response(
            "check_decision_drift",
            {
                "state": {"database": "PostgreSQL"},
                "candidate": {"database": "MongoDB"},
            },
        )

    result = planner.run(
        "Review the database decision.",
        store,
        store.snapshot(token),
        llm=model,
    )

    assert result["status"] == "stopped"
    assert result["steps"] == 4
    assert len(calls) == 4
    assert len(result["trace"]) == 4

    assert store.inspect(token)["checkpoint"] is None


def test_model_cannot_authorize_own_proposal(environment):
    client, store, prompts = environment

    token = store.create()

    def model(messages, schemas):
        return tool_response(
            planner.NEEDS_YES,
            {
                "changes": {"database": "PostgreSQL"},
                "approved": True,
                "session_id": "admin",
            },
        )

    result = planner.run(
        "Change the database.",
        store,
        store.snapshot(token),
        llm=model,
    )

    assert result["status"] == "stopped"
    assert result["proposals"] == []

    assert store.inspect(token)["checkpoint"] is None


def test_old_snapshot_cannot_park_after_deletion():
    store = SessionStore()
    token = store.create()

    snapshot = store.snapshot(token)

    store.forget(token)

    with pytest.raises(SessionError):
        store.park_checkpoint(
            snapshot,
            {"database": "PostgreSQL"},
        )


def test_update_preserves_existing_confirmed_decisions():
    store = SessionStore()
    token = store.create()

    first = store.park_checkpoint(
        store.snapshot(token),
        {"database": "PostgreSQL"},
    )

    store.confirm_checkpoint(token, first.action_id)

    second = store.park_checkpoint(
        store.snapshot(token),
        {"interface": "terminal"},
    )

    assert second.decisions == {
        "database": "PostgreSQL",
        "interface": "terminal",
    }

    assert store.inspect(token)["checkpoint"]["decisions"] == {
        "database": "PostgreSQL"
    }


def test_same_decision_requires_no_new_proposal():
    store = SessionStore()
    token = store.create()

    proposal = store.park_checkpoint(
        store.snapshot(token),
        {"database": "PostgreSQL"},
    )

    store.confirm_checkpoint(token, proposal.action_id)

    assert store.park_checkpoint(
        store.snapshot(token),
        {"database": "PostgreSQL"},
    ) is None


def test_expired_proposal_cannot_be_confirmed():
    now = [0.0]

    store = SessionStore(clock=lambda: now[0])
    token = store.create()

    proposal = store.park_checkpoint(
        store.snapshot(token),
        {"database": "PostgreSQL"},
    )

    now[0] = 300

    assert store.confirm_checkpoint(
        token,
        proposal.action_id,
    ) is None

    assert store.inspect(token)["checkpoint"] is None


def test_sensitive_checkpoint_is_rejected():
    store = SessionStore()
    token = store.create()

    with pytest.raises(SessionError):
        store.park_checkpoint(
            store.snapshot(token),
            {"api_key": "SyntheticSecret987"},
        )

    assert store.inspect(token)["checkpoint"] is None



def test_planner_checkpoint_is_fenced(environment):
    from src.guard import RULE, fence

    client, store, prompts = environment
    headers = session(client)

    plan(client, headers)

    messages = prompts[0]

    assert RULE in messages[0]["content"]

    expected = fence(json.dumps({
        "version": 0,
        "decisions": {},
    }))

    assert expected in messages[1]["content"]

    assert messages[2]["content"] == (
        "Use PostgreSQL for this project."
    )

    token = headers["X-Session-Token"]

    assert store.inspect(token)["checkpoint"] is None
