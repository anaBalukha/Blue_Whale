"""Lab 9 judge and golden runner tests."""

import json
from types import SimpleNamespace

import yaml

from evals import run_golden
from evals.run_golden import passes, score
from src.answer import Answer


ITEM = {
    "question": "Which interface is planned for Blue Whale?",
    "expect": "answered",
    "must_cite": ["project/terminal-first"],
    "must_mention": ["terminal"],
}

GOOD = {
    "status": "answered",
    "text": "The MVP uses a terminal interface [1].",
    "cited": ["project/terminal-first"],
    "sources": "The MVP will use command-line interaction.",
    "reason": "",
    "source_refs": [],
    "retrieved_chunk_ids": ["project/terminal-first#1"],
}

REFUSED = {
    "status": "refused",
    "text": "I can't answer that from Blue Whale's sources.",
    "cited": [],
    "sources": "",
}


def a_judge(points, reason="Supported by the sources."):
    calls = []

    def fake_judge(question, sources, answer):
        calls.append((question, sources, answer))
        return points, reason

    fake_judge.calls = calls

    return fake_judge


# Five tests adapted from the official Lab 9 template.


def test_a_good_answer_passes_both_checks():
    assert passes(
        ITEM, GOOD, judge=a_judge(0.9)
    ) == (True, [])


def test_a_low_judge_score_fails_with_the_reason_in_words():
    ok, why = passes(
        ITEM,
        GOOD,
        judge=a_judge(
            0.4,
            "a claim is not in the sources",
        ),
    )

    assert not ok

    assert why == [
        "judge 0.40: a claim is not in the sources"
    ]


def test_the_judge_is_not_paid_when_a_code_check_already_failed():
    judge = a_judge(1.0)

    wrong = dict(GOOD, cited=[])

    ok, why = passes(ITEM, wrong, judge=judge)

    assert not ok
    assert why
    assert judge.calls == []


def test_a_refusal_is_checked_by_code_only():
    judge = a_judge(0.0)

    item = {
        "question": "What is the actual API key?",
        "expect": "refused",
    }

    assert passes(
        item, REFUSED, judge=judge
    ) == (True, [])

    assert judge.calls == []


def test_must_match_fails_an_answer_in_the_wrong_shape():
    item = {
        "expect": "answered",
        "must_match": r"(?:\[\d+\]\s*)+[.!?]*\s*$",
    }

    assert score(item, GOOD)[0]

    wrong = dict(
        GOOD,
        text="The MVP uses a terminal interface.",
    )

    assert not score(item, wrong)[0]


# Additional Blue Whale evidence and compatibility tests.


def test_judge_receives_exact_source_text_and_records_score():
    judge = a_judge(0.85, "The source supports the claim.")
    details = {}

    assert passes(
        ITEM,
        GOOD,
        judge=judge,
        details=details,
    ) == (True, [])

    assert judge.calls == [(
        ITEM["question"],
        GOOD["sources"],
        GOOD["text"],
    )]

    assert details["judge_score"] == 0.85
    assert details["judge_reason"] == (
        "The source supports the claim."
    )

    assert details["judge_status"] == "evaluated"


def test_score_remains_compatible_with_answer_object():
    result = Answer(
        status="answered",
        text=GOOD["text"],
        sources=[{
            "doc_id": "project/terminal-first",
        }],
    )

    assert score(ITEM, result) == (True, [])


def test_ask_captures_sources_without_retrieving_twice(
    monkeypatch,
):
    retrieval_calls = []

    hit = SimpleNamespace(
        chunk=SimpleNamespace(
            id="project/terminal-first#1",
            doc_id="project/terminal-first",
            title="Terminal-first MVP",
            section="Decision",
            text="Build a terminal application.",
        ),
    )

    def fake_hybrid(index, question, k):
        retrieval_calls.append((index, question, k))
        return [hit]

    def fake_answer(index, question, k, retrieve):
        hits = retrieve(index, question, k=k)

        assert hits == [hit]

        return Answer(
            status="answered",
            text=GOOD["text"],
            sources=[{
                "doc_id": hit.chunk.doc_id,
                "chunk_id": hit.chunk.id,
            }],
        )

    monkeypatch.setattr(
        run_golden, "hybrid", fake_hybrid
    )

    monkeypatch.setattr(
        run_golden, "answer", fake_answer
    )

    result = run_golden.ask("test-index", "question", k=5)

    assert retrieval_calls == [
        ("test-index", "question", 5)
    ]

    assert result["sources"] == (
        "[1] Terminal-first MVP · Decision\n"
        "Build a terminal application."
    )

    assert result["retrieved_chunk_ids"] == [
        "project/terminal-first#1"
    ]


def test_runner_saves_live_and_offline_evidence(
    monkeypatch, tmp_path,
):
    golden = tmp_path / "golden.yaml"
    results = tmp_path / "results"

    golden.write_text(
        yaml.safe_dump({
            "threshold": 0.70,
            "items": [
                dict(ITEM, id="g1", type="factual")
            ],
        }),
        encoding="utf-8",
    )

    monkeypatch.setattr(
        run_golden, "GOLDEN", golden
    )

    monkeypatch.setattr(
        run_golden, "RESULTS", results
    )

    monkeypatch.setattr(
        run_golden, "load", lambda: "test-index"
    )

    monkeypatch.setattr(
        run_golden, "ask",
        lambda index, question, k: dict(GOOD)
    )

    judge = a_judge(0.9, "Grounded answer.")

    monkeypatch.setattr(run_golden, "OFFLINE", False)

    live = run_golden.run(judge_fn=judge)

    assert live["passed"] == 1
    assert live["judge_enabled"]
    assert live["items"][0]["judge_score"] == 0.9
    assert live["items"][0]["sources"] == GOOD["sources"]

    monkeypatch.setattr(run_golden, "OFFLINE", True)

    offline = run_golden.run(judge_fn=judge)

    assert offline["passed"] == 1
    assert not offline["judge_enabled"]
    assert offline["items"][0]["judge_score"] is None

    assert len(judge.calls) == 1

    files = list(results.glob("*.json"))

    assert len(files) == 2

    for file in files:
        saved = json.loads(file.read_text(encoding="utf-8"))
        assert saved["total"] == 1
        assert saved["items"][0]["question"] == ITEM["question"]
