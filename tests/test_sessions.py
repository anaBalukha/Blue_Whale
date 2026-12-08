"""Offline verification of application-owned sessions."""

import secrets

import pytest

from src.sessions import (
    SessionError,
    SessionStore,
    SESSION_TTL_SECONDS,
)


def test_sessions_are_isolated():
    store = SessionStore()

    first = store.create()
    second = store.create()

    assert store.append_turn(
        store.snapshot(first),
        "Use PostgreSQL.",
        "PostgreSQL selected.",
    )

    assert len(store.inspect(first)["turns"]) == 1

    assert store.inspect(second)["turns"] == []

    assert store.inspect(second)["checkpoint"] is None


def test_session_tokens_are_not_storage_keys():
    store = SessionStore()
    token = store.create()

    assert token not in store._sessions

    snapshot = store.snapshot(token)

    assert len(snapshot.key) == 64
    assert snapshot.key in store._sessions


def test_unknown_session_is_rejected():
    store = SessionStore()

    with pytest.raises(SessionError):
        store.snapshot(secrets.token_urlsafe(32))


def test_malformed_session_is_rejected():
    store = SessionStore()

    with pytest.raises(SessionError):
        store.snapshot("another-user")


def test_recent_history_is_bounded():
    store = SessionStore()
    token = store.create()

    for number in range(5):
        assert store.append_turn(
            store.snapshot(token),
            f"Question {number}",
            f"Answer {number}",
        )

    turns = store.inspect(token)["turns"]

    assert len(turns) == 2

    assert turns[0]["question"] == "Question 3"
    assert turns[1]["question"] == "Question 4"


def test_sensitive_exchange_is_not_retained():
    store = SessionStore()
    token = store.create()

    assert not store.append_turn(
        store.snapshot(token),
        "My API key is SyntheticSecret987.",
        "Received.",
    )

    assert store.inspect(token)["turns"] == []


def test_expired_session_removes_checkpoint_and_proposal():
    now = [0.0]

    store = SessionStore(clock=lambda: now[0])
    token = store.create()
    key = store.snapshot(token).key

    proposal = store.gate.propose(
        key,
        {"database": "PostgreSQL"},
    )

    store.gate.confirm(key, proposal.action_id)

    pending = store.gate.propose(
        key,
        {"database": "MongoDB"},
    )

    now[0] = SESSION_TTL_SECONDS

    assert store.expire() == 1

    assert store.memory.count() == 0

    assert store.gate.confirm(
        key, pending.action_id
    ) is None

    with pytest.raises(SessionError):
        store.inspect(token)


def test_deletion_clears_every_memory_type():
    store = SessionStore()

    token = store.create()
    key = store.snapshot(token).key

    assert store.append_turn(
        store.snapshot(token),
        "Use PostgreSQL.",
        "Understood.",
    )

    proposal = store.gate.propose(
        key,
        {"database": "PostgreSQL"},
    )

    store.gate.confirm(key, proposal.action_id)

    pending = store.gate.propose(
        key,
        {"database": "MongoDB"},
    )

    assert store.forget(token) == {
        "checkpoints_deleted": 1,
        "proposals_deleted": 1,
        "exchanges_deleted": 1,
    }

    assert store.inspect(token)["checkpoint"] is None
    assert store.inspect(token)["turns"] == []

    assert store.gate.confirm(
        key, pending.action_id
    ) is None


def test_inflight_turn_cannot_restore_deleted_history():
    store = SessionStore()
    token = store.create()

    old_snapshot = store.snapshot(token)

    store.forget(token)

    assert not store.append_turn(
        old_snapshot,
        "Old question",
        "Old answer",
    )

    assert store.inspect(token)["turns"] == []


def test_memory_inspection_returns_a_copy():
    store = SessionStore()
    token = store.create()

    assert store.append_turn(
        store.snapshot(token),
        "Question",
        "Original answer",
    )

    result = store.inspect(token)

    result["turns"][0]["answer"] = "Modified"

    assert (
        store.inspect(token)["turns"][0]["answer"]
        == "Original answer"
    )
