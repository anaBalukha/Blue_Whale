"""Privacy regression tests for grounded answer logging."""

import json
from types import SimpleNamespace

import pytest

from src.answer import answer


@pytest.mark.parametrize("grounded", [True, False])
def test_raw_question_is_not_persisted(
    grounded, monkeypatch, tmp_path
):
    log = tmp_path / "answers.jsonl"

    monkeypatch.setattr("src.answer.ANSWER_LOG", log)
    monkeypatch.setenv("BLUE_WHALE_MIN_SCORE", "0.30")

    marker = "SyntheticPrivateCustomer987"

    question = (
        f"My private identifier is {marker}. "
        "Which interface is planned?"
    )

    hit = SimpleNamespace(
        score=0.9,
        chunk=SimpleNamespace(
            id="test-doc#1",
            doc_id="test-doc",
            title="Trusted decision",
            section="Interface",
            text="The MVP uses a terminal interface.",
        ),
    )

    result = answer(
        None,
        question,
        retrieve=lambda *args, **kwargs: [hit],
        llm=lambda *args, **kwargs: {
            "answer": "The MVP uses a terminal [1].",
            "citations": [1],
            "grounded": grounded,
        },
    )

    raw = log.read_text(encoding="utf-8")
    record = json.loads(raw)

    assert marker not in raw
    assert question not in raw
    assert "question" not in record

    assert record["status"] == result.status
    assert record["best_score"] == 0.9
    assert record["retrieved"] == ["test-doc#1"]

    if grounded:
        assert result.status == "answered"
        assert record["cited"] == ["test-doc#1"]
    else:
        assert result.status == "refused"
        assert record["cited"] == []
