"""Verify retention through the actual operational log writers."""

import json

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from src.answer import answer
from src.act import call_tool
from src.drift_core import log_run
from src import llm
from src.privacy import RETENTION_DAYS


@pytest.mark.parametrize("kind", [
    "answers",
    "usage",
    "tools",
    "drift",
])
def test_operational_writer_removes_expired_records(
    kind, monkeypatch, tmp_path
):
    path = tmp_path / f"{kind}.jsonl"

    expired = {
        "ts": (
            datetime.now(timezone.utc)
            - timedelta(days=RETENTION_DAYS + 1)
        ).isoformat(),
        "marker": "ExpiredSyntheticPrivateData123",
    }

    path.write_text(
        json.dumps(expired) + "\n",
        encoding="utf-8",
    )

    if kind == "answers":
        monkeypatch.setattr("src.answer.ANSWER_LOG", path)
        monkeypatch.setenv("BLUE_WHALE_MIN_SCORE", "0.30")

        result = answer(
            None,
            "Unrelated question",
            retrieve=lambda *args, **kwargs: [],
        )

        assert result.status == "refused"

    elif kind == "usage":
        monkeypatch.setattr(llm, "LOG_PATH", path)
        monkeypatch.setattr(llm, "OFFLINE", True)

        llm.log_usage(
            SimpleNamespace(
                model=llm.offline.MODEL,
                usage=None,
            )
        )

    elif kind == "tools":
        monkeypatch.setenv(
            "BLUE_WHALE_TOOL_LOG", str(path)
        )

        call_tool(
            {"name": "unknown_tool"},
            {},
            None,
        )

    elif kind == "drift":
        monkeypatch.setenv(
            "BLUE_WHALE_DRIFT_LOG", str(path)
        )

        log_run({
            "status": "consistent",
            "conflicts": [],
        })

    raw = path.read_text(encoding="utf-8")

    assert "ExpiredSyntheticPrivateData123" not in raw

    records = [
        json.loads(line)
        for line in raw.splitlines()
    ]

    assert len(records) == 1
    assert "ts" in records[0]
