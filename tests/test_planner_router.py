"""Offline integration of the planner and fallback router."""

import json

from src import planner, router
from src.sessions import SessionStore


def test_planner_fallback_preserves_model_affinity(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(
        router, "LOG", tmp_path / "router.jsonl"
    )

    monkeypatch.setenv(
        "BLUE_WHALE_TOOL_LOG",
        str(tmp_path / "tools.jsonl"),
    )

    primary, fallback = router.validate_chain("chat")

    attempts = []

    def provider(messages, schemas, *, model, timeout):
        attempts.append(model)

        if model == primary:
            raise TimeoutError("Synthetic timeout.")

        if len(attempts) == 2:
            return {
                "content": None,
                "tool_calls": [{
                    "id": "synthetic-drift",
                    "name": "check_decision_drift",
                    "arguments": json.dumps({
                        "state": {
                            "database": "PostgreSQL"
                        },
                        "candidate": {
                            "database": "MongoDB"
                        },
                    }),
                }],
            }

        return {
            "content": None,
            "tool_calls": [{
                "id": "synthetic-proposal",
                "name": planner.NEEDS_YES,
                "arguments": json.dumps({
                    "changes": {
                        "database": "PostgreSQL"
                    },
                }),
            }],
        }

    monkeypatch.setattr(
        router, "one_call", provider
    )

    store = SessionStore()
    token = store.create()

    result = planner.run(
        "Review and update the database decision.",
        store,
        store.snapshot(token),
    )

    assert attempts == [
        primary, fallback, fallback
    ]

    assert result["status"] == "needs_confirmation"
    assert result["steps"] == 2

    assert store.inspect(token)["checkpoint"] is None

    assert router.summary()["answered_from_cache"] == 0

    proposal = result["proposals"][0]

    checkpoint = store.confirm_checkpoint(
        token, proposal["action_id"]
    )

    assert checkpoint.decisions == {
        "database": "PostgreSQL"
    }

    assert len(attempts) == 3


def test_planner_degrades_without_state_change(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(
        router, "LOG", tmp_path / "router.jsonl"
    )

    attempts = []

    def provider(messages, schemas, *, model, timeout):
        attempts.append(model)
        raise TimeoutError("Synthetic timeout.")

    monkeypatch.setattr(
        router, "one_call", provider
    )

    store = SessionStore()
    token = store.create()

    result = planner.run(
        "Update the project checkpoint.",
        store,
        store.snapshot(token),
    )

    assert len(attempts) == 2

    assert result["status"] == "degraded"
    assert result["text"] == router.SORRY
    assert result["proposals"] == []

    assert store.inspect(token)["checkpoint"] is None

    assert router.summary()["answered_from_cache"] == 0
