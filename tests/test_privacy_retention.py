import json

from datetime import datetime, timedelta, timezone

from src.privacy import (
    RETENTION_DAYS,
    append_log,
    prune_log,
)


def write_records(path, records):
    path.write_text(
        "".join(json.dumps(row) + "\n" for row in records),
        encoding="utf-8",
    )


def read_records(path):
    return [
        json.loads(line)
        for line in path.read_text(
            encoding="utf-8"
        ).splitlines()
    ]


def test_expired_records_are_removed(tmp_path):
    path = tmp_path / "answers.jsonl"
    now = datetime.now(timezone.utc)

    old = {
        "ts": (
            now - timedelta(days=RETENTION_DAYS + 1)
        ).isoformat(),
        "status": "old",
    }

    recent = {
        "ts": (
            now - timedelta(days=1)
        ).isoformat(),
        "status": "recent",
    }

    write_records(path, [old, recent])

    assert prune_log(path, now=now) == 1
    assert read_records(path) == [recent]


def test_invalid_timestamps_are_removed(tmp_path):
    path = tmp_path / "answers.jsonl"

    write_records(path, [
        {"status": "missing timestamp"},
        {"ts": "invalid"},
        {"ts": "2026-12-01T12:00:00"},
    ])

    assert prune_log(path) == 3
    assert read_records(path) == []


def test_malformed_json_is_removed(tmp_path):
    path = tmp_path / "answers.jsonl"

    path.write_text(
        "invalid json\n",
        encoding="utf-8",
    )

    assert prune_log(path) == 1
    assert path.read_text(encoding="utf-8") == ""


def test_missing_log_is_safe(tmp_path):
    path = tmp_path / "missing.jsonl"

    assert prune_log(path) == 0
    assert not path.exists()


def test_append_applies_retention(tmp_path):
    path = tmp_path / "usage.jsonl"
    now = datetime.now(timezone.utc)

    old = {
        "ts": (
            now - timedelta(days=RETENTION_DAYS + 1)
        ).isoformat(),
    }

    new = {
        "ts": now.isoformat(),
        "status": "new",
    }

    write_records(path, [old])

    append_log(path, new)

    assert read_records(path) == [new]


def test_append_creates_log(tmp_path):
    path = tmp_path / "logs" / "usage.jsonl"

    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "status": "new",
    }

    append_log(path, record)

    assert read_records(path) == [record]


def test_retention_boundary(tmp_path):
    path = tmp_path / "usage.jsonl"
    now = datetime.now(timezone.utc)

    record = {
        "ts": (
            now - timedelta(days=RETENTION_DAYS)
        ).isoformat(),
    }

    write_records(path, [record])

    assert prune_log(path, now=now) == 0
    assert read_records(path) == [record]
