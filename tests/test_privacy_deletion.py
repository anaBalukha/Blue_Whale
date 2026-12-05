import json

from datetime import datetime, timedelta, timezone

import pytest

from src.privacy import (
    LOG_LOCATIONS,
    RETENTION_DAYS,
    main,
    operational_logs,
)


@pytest.fixture
def isolated_logs(monkeypatch, tmp_path):
    for name, (variable, _) in LOG_LOCATIONS.items():
        path = tmp_path / f"{name}.jsonl"

        monkeypatch.setenv(variable, str(path))

        path.write_text(
            json.dumps({
                "ts": datetime.now(timezone.utc).isoformat(),
                "marker": "SyntheticPrivateData",
            }) + "\n",
            encoding="utf-8",
        )

    return operational_logs()


def test_status_does_not_delete_logs(isolated_logs, capsys):
    assert main(["status"]) == 0

    assert all(
        path.exists()
        for path in isolated_logs.values()
    )

    assert "exists" in capsys.readouterr().out


def test_delete_requires_confirmation(isolated_logs):
    with pytest.raises(SystemExit) as exc:
        main(["delete"])

    assert exc.value.code != 0

    assert all(
        path.exists()
        for path in isolated_logs.values()
    )


def test_confirmed_delete_removes_operational_logs(
    isolated_logs, tmp_path
):
    unrelated = tmp_path / "evaluation-evidence.json"
    unrelated.write_text("preserve this", encoding="utf-8")

    assert main(["delete", "--confirm"]) == 0

    assert all(
        not path.exists()
        for path in isolated_logs.values()
    )

    assert unrelated.read_text(
        encoding="utf-8"
    ) == "preserve this"


def test_repeated_deletion_is_safe(isolated_logs):
    assert main(["delete", "--confirm"]) == 0
    assert main(["delete", "--confirm"]) == 0


def test_prune_removes_only_expired_records(isolated_logs):
    now = datetime.now(timezone.utc)

    old = {
        "ts": (
            now - timedelta(days=RETENTION_DAYS + 1)
        ).isoformat(),
        "marker": "expired",
    }

    for path in isolated_logs.values():
        with path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(old) + "\n")

    assert main(["prune"]) == 0

    for path in isolated_logs.values():
        raw = path.read_text(encoding="utf-8")

        assert "expired" not in raw
        assert "SyntheticPrivateData" in raw
