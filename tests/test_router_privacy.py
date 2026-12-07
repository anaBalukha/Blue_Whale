"""Verify router telemetry retention and confirmed deletion."""

import json

from datetime import datetime, timedelta, timezone

import pytest

from src import privacy, router


def configure_logs(monkeypatch, tmp_path):
    for name, (variable, _) in privacy.LOG_LOCATIONS.items():
        monkeypatch.setenv(
            variable,
            str(tmp_path / f"{name}.jsonl"),
        )

    path = tmp_path / "router.jsonl"

    monkeypatch.setattr(router, "LOG", path)

    assert privacy.operational_logs()["router"] == path

    return path


def synthetic_model(messages, tools, **kwargs):
    return {
        "content": "Synthetic answer.",
        "tool_calls": [],
        "usage": {"cost_usd": 0.0},
    }


def test_router_write_prunes_expired_records(
    monkeypatch, tmp_path
):
    path = configure_logs(monkeypatch, tmp_path)

    expired = {
        "ts": (
            datetime.now(timezone.utc)
            - timedelta(days=8)
        ).isoformat(),
        "outcome": "expired",
    }

    path.write_text(
        json.dumps(expired) + "\n",
        encoding="utf-8",
    )

    question = "SyntheticPrivateQuestion987"

    router.complete(
        [{"role": "user", "content": question}],
        call=synthetic_model,
        cache_public=False,
    )

    content = path.read_text(encoding="utf-8")

    rows = [
        json.loads(line)
        for line in content.splitlines()
    ]

    assert len(rows) == 1
    assert rows[0]["outcome"] == "ok"

    assert question not in content
    assert "Synthetic answer." not in content


def test_router_log_requires_confirmed_deletion(
    monkeypatch, tmp_path, capsys
):
    path = configure_logs(monkeypatch, tmp_path)

    router.complete(
        [{"role": "user", "content": "Synthetic request"}],
        call=synthetic_model,
    )

    assert path.exists()

    with pytest.raises(SystemExit) as error:
        privacy.main(["delete"])

    assert error.value.code == 2
    assert path.exists()

    privacy.main(["delete", "--confirm"])

    assert not path.exists()

    capsys.readouterr()

    privacy.main(["status"])

    output = capsys.readouterr().out

    assert "router absent" in output
    assert len(privacy.operational_logs()) == 5

    for file in privacy.operational_logs().values():
        assert not file.exists()
