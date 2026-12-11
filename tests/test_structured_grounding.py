from types import SimpleNamespace

import pytest

import src.answer as grounding


def hit():
    return SimpleNamespace(
        score=0.9,
        chunk=SimpleNamespace(
            id="sample#1",
            doc_id="sample",
            title="Project decision",
            section="Interface",
            text="The project uses a terminal.",
        ),
    )


def response(claims):
    return {
        "grounded": True,
        "claims": claims,
    }


def claim(text, numbers):
    return {
        "text": text,
        "source_numbers": numbers,
    }


def test_rendered_citations_are_consistent():
    reply = grounding.render_structured_reply(
        response([
            claim("The project uses a terminal.", [1]),
            claim("The web interface is deferred", [2, 1]),
        ])
    )

    assert reply.answer == (
        "The project uses a terminal [1]. "
        "The web interface is deferred [1][2]."
    )

    assert reply.citations == [1, 2]

    assert grounding.check_citations(reply, 2) is None


@pytest.mark.parametrize("claims", [
    [],
    [claim("A supported statement.", [])],
    [claim("A supported statement.", [0])],
    [claim("A supported statement.", [-1])],
    [claim("A supported statement.", ["1"])],
    [claim("A supported statement.", [True])],
    [claim("", [1])],
    [claim("First sentence. Second sentence.", [1])],
    [claim("A statement [1].", [1])],
    [claim("First line\nSecond line", [1])],
])
def test_invalid_claims_are_refused(claims):
    with pytest.raises(grounding.InvalidGroundedReply):
        grounding.render_structured_reply(response(claims))


def test_ungrounded_reply_is_not_rendered():
    reply = grounding.render_structured_reply({
        "grounded": False,
        "claims": [],
    })

    assert not reply.grounded
    assert not reply.answer
    assert not reply.citations


def test_live_adapter_uses_structured_schema(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(grounding, "OFFLINE", False)

    monkeypatch.setattr(
        grounding,
        "ANSWER_LOG",
        tmp_path / "answers.jsonl",
    )

    def fake_model(prompt, *, schema):
        assert "claims" in schema["properties"]
        assert "source_numbers field" in prompt
        assert "Never use outside knowledge" in prompt

        return response([
            claim("The project uses a terminal", [1])
        ])

    monkeypatch.setattr(
        grounding, "complete_json", fake_model
    )

    result = grounding.answer(
        None,
        "Which interface?",
        retrieve=lambda *a, **kw: [hit()],
    )

    assert result.status == "answered"
    assert result.text == "The project uses a terminal [1]."


def test_unknown_source_is_still_refused(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(grounding, "OFFLINE", False)

    monkeypatch.setattr(
        grounding,
        "ANSWER_LOG",
        tmp_path / "answers.jsonl",
    )

    monkeypatch.setattr(
        grounding,
        "complete_json",
        lambda *a, **kw: response([
            claim("The project uses a terminal", [2])
        ]),
    )

    result = grounding.answer(
        None,
        "Which interface?",
        retrieve=lambda *a, **kw: [hit()],
    )

    assert result.status == "refused"
    assert "never retrieved" in result.reason
    assert not result.sources
