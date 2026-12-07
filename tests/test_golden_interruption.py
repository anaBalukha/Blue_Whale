import json

import pytest
import yaml

from evals import run_golden
from src.llm import ProviderUnavailable


def test_live_pacing_and_partial_evidence(monkeypatch, tmp_path):
    golden = tmp_path / "golden.yaml"
    results = tmp_path / "results"

    items = [
        {
            "id": f"g{i}",
            "type": "factual",
            "question": f"Synthetic question {i}",
            "expect": "answered",
        }
        for i in range(1, 4)
    ]

    golden.write_text(
        yaml.safe_dump({
            "threshold": 0.70,
            "items": items,
        }),
        encoding="utf-8",
    )

    calls = []
    delays = []

    def fake_ask(index, question, k):
        calls.append(question)

        if len(calls) == 3:
            raise ProviderUnavailable(
                "Model provider rate limit reached."
            )

        return {
            "status": "answered",
            "text": "Synthetic answer",
            "reason": "",
            "cited": [],
            "sources": "",
            "source_refs": [],
            "retrieved_chunk_ids": [],
        }

    monkeypatch.setattr(run_golden, "OFFLINE", False)
    monkeypatch.setattr(run_golden, "GOLDEN", golden)
    monkeypatch.setattr(run_golden, "RESULTS", results)
    monkeypatch.setattr(run_golden, "load", lambda: None)
    monkeypatch.setattr(run_golden, "ask", fake_ask)
    monkeypatch.setattr(run_golden.time, "sleep", delays.append)

    with pytest.raises(ProviderUnavailable):
        run_golden.run(
            use_judge=False,
            case_delay=15,
        )

    assert delays == [15, 15]
    assert len(calls) == 3

    files = list(results.glob("*-interrupted.json"))

    assert len(files) == 1

    report = json.loads(files[0].read_text(encoding="utf-8"))

    assert report["status"] == "interrupted"
    assert report["completed_cases"] == 2
    assert report["passed_cases"] == 2
    assert report["total"] == 3
    assert report["interrupted_item"] == "g3"
    assert report["threshold"] == 0.70
    assert len(report["items"]) == 2
    assert "pass_rate" not in report
