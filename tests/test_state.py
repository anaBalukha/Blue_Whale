import pytest

from src.memory import (
    MemoryStore,
    StaleCheckpointError,
)


def test_empty_session():
    store = MemoryStore()

    assert store.recall("session-a") is None
    assert store.count() == 0


def test_session_scope_isolation():
    store = MemoryStore()

    store.commit(
        "session-a",
        {"database": "PostgreSQL"},
        previous_version=0,
    )

    assert store.recall("session-b") is None

    store.commit(
        "session-b",
        {"database": "SQLite"},
        previous_version=0,
    )

    assert store.recall(
        "session-a"
    ).decisions == {"database": "PostgreSQL"}

    assert store.recall(
        "session-b"
    ).decisions == {"database": "SQLite"}


def test_lifetime_is_enforced():
    now = [0.0]

    store = MemoryStore(
        ttl_seconds=60,
        clock=lambda: now[0],
    )

    store.commit(
        "session-a",
        {"database": "PostgreSQL"},
        previous_version=0,
    )

    now[0] = 59

    assert store.recall("session-a") is not None

    now[0] = 60

    assert store.recall("session-a") is None
    assert store.count() == 0


def test_expire_physically_removes_entries():
    now = [0.0]

    store = MemoryStore(
        ttl_seconds=10,
        clock=lambda: now[0],
    )

    store.commit(
        "session-a",
        {"database": "PostgreSQL"},
        previous_version=0,
    )

    now[0] = 10

    assert store.expire() == 1
    assert store.expire() == 0
    assert store.count() == 0


def test_deletion_is_immediate_and_scoped():
    store = MemoryStore()

    for session in ("session-a", "session-b"):
        store.commit(
            session,
            {"database": "PostgreSQL"},
            previous_version=0,
        )

    assert store.forget("session-a") == 1
    assert store.recall("session-a") is None
    assert store.forget("session-a") == 0

    assert store.recall("session-b") is not None
    assert store.count() == 1


def test_explicit_authorized_update():
    store = MemoryStore()

    first = store.commit(
        "session-a",
        {"database": "PostgreSQL"},
        previous_version=0,
    )

    second = store.commit(
        "session-a",
        {"database": "MongoDB"},
        previous_version=first.version,
        previous_generation=first.generation,
    )

    assert second.version == 2
    assert store.recall(
        "session-a"
    ).decisions == {"database": "MongoDB"}


def test_stale_checkpoint_cannot_overwrite_newer_state():
    store = MemoryStore()

    first = store.commit(
        "session-a",
        {"database": "PostgreSQL"},
        previous_version=0,
    )

    store.commit(
        "session-a",
        {"database": "MongoDB"},
        previous_version=1,
        previous_generation=first.generation,
    )

    with pytest.raises(StaleCheckpointError):
        store.commit(
            "session-a",
            {"database": "SQLite"},
            previous_version=1,
            previous_generation=first.generation,
        )

    assert store.recall(
        "session-a"
    ).decisions == {"database": "MongoDB"}


def test_external_mutation_does_not_change_state():
    store = MemoryStore()

    decisions = {"database": "PostgreSQL"}

    result = store.commit(
        "session-a",
        decisions,
        previous_version=0,
    )

    decisions["database"] = "SQLite"
    result.decisions["database"] = "MongoDB"

    recalled = store.recall("session-a")

    recalled.decisions["database"] = "Other"

    assert store.recall(
        "session-a"
    ).decisions == {"database": "PostgreSQL"}


@pytest.mark.parametrize("session", ["", "   ", None])
def test_invalid_session_rejected(session):
    store = MemoryStore()

    with pytest.raises(ValueError):
        store.recall(session)


@pytest.mark.parametrize(
    "decisions",
    [
        [],
        {"database": 123},
        {"": "PostgreSQL"},
        {"database": ""},
        {"database": "a" * 1001},
    ],
)
def test_invalid_checkpoint_rejected(decisions):
    store = MemoryStore()

    with pytest.raises(ValueError):
        store.commit(
            "session-a",
            decisions,
            previous_version=0,
        )

    assert store.count() == 0


def test_deleted_session_rejects_old_generation():
    store = MemoryStore()

    old = store.commit(
        "session-a",
        {"database": "PostgreSQL"},
        previous_version=0,
    )

    store.forget("session-a")

    fresh = store.commit(
        "session-a",
        {"database": "SQLite"},
        previous_version=0,
    )

    assert old.version == fresh.version == 1
    assert old.generation != fresh.generation

    with pytest.raises(StaleCheckpointError):
        store.commit(
            "session-a",
            {"database": "MongoDB"},
            previous_version=old.version,
            previous_generation=old.generation,
        )

    assert store.recall(
        "session-a"
    ).decisions == {"database": "SQLite"}


def test_expired_session_rejects_old_generation():
    now = [0.0]

    store = MemoryStore(
        ttl_seconds=10,
        clock=lambda: now[0],
    )

    old = store.commit(
        "session-a",
        {"database": "PostgreSQL"},
        previous_version=0,
    )

    now[0] = 10

    fresh = store.commit(
        "session-a",
        {"database": "SQLite"},
        previous_version=0,
    )

    assert old.version == fresh.version
    assert old.generation != fresh.generation

    with pytest.raises(StaleCheckpointError):
        store.commit(
            "session-a",
            {"database": "MongoDB"},
            previous_version=old.version,
            previous_generation=old.generation,
        )


def test_existing_checkpoint_requires_generation():
    store = MemoryStore()

    first = store.commit(
        "session-a",
        {"database": "PostgreSQL"},
        previous_version=0,
    )

    with pytest.raises(StaleCheckpointError):
        store.commit(
            "session-a",
            {"database": "MongoDB"},
            previous_version=first.version,
        )


def test_reads_do_not_extend_lifetime():
    now = [0.0]

    store = MemoryStore(
        ttl_seconds=10,
        clock=lambda: now[0],
    )

    store.commit(
        "session-a",
        {"database": "PostgreSQL"},
        previous_version=0,
    )

    now[0] = 9
    assert store.recall("session-a") is not None

    now[0] = 10
    assert store.recall("session-a") is None
