import pytest

from src.agent import (
    ConfirmationGate,
    ProposalError,
)

from src.memory import MemoryStore


def test_proposal_does_not_modify_memory():
    memory = MemoryStore()
    gate = ConfirmationGate(memory)

    gate.propose(
        "session-a",
        {"database": "PostgreSQL"},
    )

    assert memory.recall("session-a") is None


def test_confirmation_writes_exactly_once():
    memory = MemoryStore()
    gate = ConfirmationGate(memory)

    proposal = gate.propose(
        "session-a",
        {"database": "PostgreSQL"},
    )

    assert memory.recall("session-a") is None

    result = gate.confirm(
        "session-a",
        proposal.action_id,
    )

    assert result.version == 1
    assert result.decisions == {"database": "PostgreSQL"}

    assert gate.confirm(
        "session-a",
        proposal.action_id,
    ) is None

    assert memory.recall("session-a").version == 1


def test_other_session_cannot_confirm():
    memory = MemoryStore()
    gate = ConfirmationGate(memory)

    proposal = gate.propose(
        "session-a",
        {"database": "PostgreSQL"},
    )

    with pytest.raises(ProposalError):
        gate.confirm(
            "session-b",
            proposal.action_id,
        )

    assert memory.count() == 0

    assert gate.confirm(
        "session-a",
        proposal.action_id,
    ) is not None


def test_expired_proposal_cannot_write():
    now = [0.0]

    memory = MemoryStore(
        clock=lambda: now[0],
    )

    gate = ConfirmationGate(
        memory,
        ttl_seconds=10,
        clock=lambda: now[0],
    )

    proposal = gate.propose(
        "session-a",
        {"database": "PostgreSQL"},
    )

    now[0] = 10

    assert gate.confirm(
        "session-a",
        proposal.action_id,
    ) is None

    assert memory.count() == 0


def test_rejection_does_not_write():
    memory = MemoryStore()
    gate = ConfirmationGate(memory)

    proposal = gate.propose(
        "session-a",
        {"database": "PostgreSQL"},
    )

    assert gate.reject(
        "session-a",
        proposal.action_id,
    )

    assert gate.confirm(
        "session-a",
        proposal.action_id,
    ) is None

    assert memory.count() == 0


def test_changed_checkpoint_rejects_stale_proposal():
    memory = MemoryStore()
    gate = ConfirmationGate(memory)

    first = memory.commit(
        "session-a",
        {"database": "PostgreSQL"},
        previous_version=0,
    )

    proposal = gate.propose(
        "session-a",
        {"database": "MongoDB"},
    )

    memory.commit(
        "session-a",
        {"database": "SQLite"},
        previous_version=first.version,
        previous_generation=first.generation,
    )

    with pytest.raises(ProposalError):
        gate.confirm(
            "session-a",
            proposal.action_id,
        )

    assert memory.recall(
        "session-a"
    ).decisions == {"database": "SQLite"}


def test_new_proposal_replaces_previous_proposal():
    memory = MemoryStore()
    gate = ConfirmationGate(memory)

    old = gate.propose(
        "session-a",
        {"database": "MongoDB"},
    )

    fresh = gate.propose(
        "session-a",
        {"database": "PostgreSQL"},
    )

    assert gate.confirm(
        "session-a",
        old.action_id,
    ) is None

    result = gate.confirm(
        "session-a",
        fresh.action_id,
    )

    assert result.decisions == {"database": "PostgreSQL"}


def test_returned_proposal_cannot_be_mutated():
    memory = MemoryStore()
    gate = ConfirmationGate(memory)

    decisions = {"database": "PostgreSQL"}

    proposal = gate.propose(
        "session-a",
        decisions,
    )

    decisions["database"] = "SQLite"

    proposal.decisions["database"] = "MongoDB"

    result = gate.confirm(
        "session-a",
        proposal.action_id,
    )

    assert result.decisions == {"database": "PostgreSQL"}


def test_forget_removes_memory_and_pending_proposals():
    memory = MemoryStore()
    gate = ConfirmationGate(memory)

    memory.commit(
        "session-a",
        {"database": "PostgreSQL"},
        previous_version=0,
    )

    proposal = gate.propose(
        "session-a",
        {"database": "MongoDB"},
    )

    assert gate.forget("session-a") == {
        "checkpoints_deleted": 1,
        "proposals_deleted": 1,
    }

    assert memory.recall("session-a") is None

    assert gate.confirm(
        "session-a",
        proposal.action_id,
    ) is None


def test_recreated_memory_cannot_accept_old_proposal():
    memory = MemoryStore()
    gate = ConfirmationGate(memory)

    memory.commit(
        "session-a",
        {"database": "PostgreSQL"},
        previous_version=0,
    )

    proposal = gate.propose(
        "session-a",
        {"database": "MongoDB"},
    )

    memory.forget("session-a")

    memory.commit(
        "session-a",
        {"database": "SQLite"},
        previous_version=0,
    )

    with pytest.raises(ProposalError):
        gate.confirm(
            "session-a",
            proposal.action_id,
        )

    assert memory.recall(
        "session-a"
    ).decisions == {"database": "SQLite"}


def test_unknown_action_id_does_not_modify_state():
    memory = MemoryStore()
    gate = ConfirmationGate(memory)

    assert gate.confirm(
        "session-a",
        "nonexistent-action",
    ) is None

    assert memory.count() == 0


def test_invalid_proposal_does_not_create_pending_action():
    memory = MemoryStore()
    gate = ConfirmationGate(memory)

    with pytest.raises(ValueError):
        gate.propose(
            "session-a",
            {"database": 123},
        )

    assert gate.forget("session-a") == {
        "checkpoints_deleted": 0,
        "proposals_deleted": 0,
    }


def test_forget_before_first_confirmation():
    memory = MemoryStore()
    gate = ConfirmationGate(memory)

    proposal = gate.propose(
        "session-a",
        {"database": "PostgreSQL"},
    )

    assert gate.forget("session-a") == {
        "checkpoints_deleted": 0,
        "proposals_deleted": 1,
    }

    assert gate.confirm(
        "session-a",
        proposal.action_id,
    ) is None

    assert memory.count() == 0


def test_checkpoint_expiry_invalidates_pending_update():
    now = [0.0]

    memory = MemoryStore(
        ttl_seconds=10,
        clock=lambda: now[0],
    )

    gate = ConfirmationGate(
        memory,
        ttl_seconds=300,
        clock=lambda: now[0],
    )

    memory.commit(
        "session-a",
        {"database": "PostgreSQL"},
        previous_version=0,
    )

    proposal = gate.propose(
        "session-a",
        {"database": "MongoDB"},
    )

    now[0] = 10

    with pytest.raises(ProposalError):
        gate.confirm(
            "session-a",
            proposal.action_id,
        )

    assert memory.recall("session-a") is None


def test_concurrent_confirmation_commits_once():
    from concurrent.futures import ThreadPoolExecutor

    memory = MemoryStore()
    gate = ConfirmationGate(memory)

    proposal = gate.propose(
        "session-a",
        {"database": "PostgreSQL"},
    )

    def confirm(_):
        return gate.confirm(
            "session-a",
            proposal.action_id,
        )

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(confirm, range(8)))

    assert sum(
        result is not None
        for result in results
    ) == 1

    assert memory.recall("session-a").version == 1
