import pytest

from src.recovery import recover, follow_up, WARNING


def reply(values, uncertain=False):
    return {"uncertain": uncertain, "decisions": [
        {"field": k, "value": v} for k, v in values.items()
    ]}


def scripted(*answers):
    calls = []
    def model(operation, payload):
        calls.append((operation, payload))
        return answers[len(calls)-1]
    return model, calls


def test_recovery_once_and_follow_up_without_state_write():
    state = {"database": "PostgreSQL", "interface": "terminal"}
    model, calls = scripted(reply({"database": "MongoDB"}), reply(state), reply(state))
    result = recover(state, "Use MongoDB for the database.", model=model)
    assert result["status"] == "recovered"
    assert result["regenerations"] == 1
    assert result["conflicts"] == [{"field": "database", "expected": "PostgreSQL", "proposed": "MongoDB"}]
    assert result["corrected_decisions"] == state
    assert "MongoDB" not in result["response"]
    assert follow_up(result, model=model)["consistent"]
    assert [op for op, _ in calls] == ["extract", "recover", "follow_up"]
    assert "effective_state" not in calls[2][1]
    assert state == {"database": "PostgreSQL", "interface": "terminal"}


def test_explicit_override_takes_priority():
    model, calls = scripted(reply({"database": "MongoDB"}))
    result = recover({"database": "PostgreSQL"}, "Use MongoDB.", {"database": "MongoDB"}, model=model)
    assert result["status"] == "consistent"
    assert result["regenerations"] == 0
    assert len(calls) == 1


@pytest.mark.parametrize("candidate", [{"database": "PostgreSQL"}, {}])
def test_no_conflict_does_not_regenerate(candidate):
    model, calls = scripted(reply(candidate))
    result = recover({"database": "PostgreSQL"}, "Candidate statement.", model=model)
    assert result["status"] == "consistent"
    assert len(calls) == 1


@pytest.mark.parametrize("bad", [
    reply({"database": "MongoDB"}), reply({}),
    reply({"database": "PostgreSQL", "untracked": "value"}),
    reply({"database": "PostgreSQL"}, uncertain=True),
    {"uncertain": False, "decisions": [{"field": "database", "value": "PostgreSQL"}]*2},
    {"uncertain": False, "decisions": [{"field": "database", "value": 1}]},
])
def test_bad_regeneration_warns_without_retry(bad):
    model, calls = scripted(reply({"database": "MongoDB"}), bad)
    result = recover({"database": "PostgreSQL"}, "Use MongoDB.", model=model)
    assert result["status"] == "needs_clarification"
    assert result["response"] == WARNING
    assert result["corrected_decisions"] is None
    assert len(calls) == 2 and result["regenerations"] == 1


def test_uncertain_extraction_does_not_regenerate():
    model, calls = scripted(reply({}, uncertain=True))
    result = recover({"database": "PostgreSQL"}, "Not sure.", model=model)
    assert result["status"] == "needs_clarification"
    assert result["detection"] is None
    assert len(calls) == 1


def test_provider_failure_is_sanitized():
    def unavailable(*args):
        raise RuntimeError("private provider detail")
    result = recover({"database": "PostgreSQL"}, "Use MongoDB.", model=unavailable)
    assert result["status"] == "needs_clarification"
    assert "private provider detail" not in str(result)


def test_mixed_authorized_change_and_drift():
    state = {"database": "PostgreSQL", "interface": "terminal"}
    changes = {"database": "MongoDB"}
    model, calls = scripted(reply({"database": "MongoDB", "interface": "web"}),
                           reply({"database": "MongoDB", "interface": "terminal"}))
    result = recover(state, "Use MongoDB and web.", changes, model=model)
    assert result["status"] == "recovered"
    assert [c["field"] for c in result["conflicts"]] == ["interface"]
    assert state["database"] == "PostgreSQL"


def test_follow_up_detects_repeated_contradiction():
    model, calls = scripted(reply({"database": "MongoDB"}), reply({"database": "PostgreSQL"}), reply({"database": "MongoDB"}))
    result = recover({"database": "PostgreSQL"}, "Use MongoDB.", model=model)
    assert not follow_up(result, model=model)["consistent"]


def test_invalid_input_never_calls_model():
    model, calls = scripted()
    with pytest.raises(ValueError):
        recover({"database": 42}, "Use MongoDB.", model=model)
    assert not calls


# Live wire-contract regressions, with no external provider calls.
from src import recovery


def test_extract_wire_null_means_no_assertion():
    raw = {"uncertain": False, "decisions": {"language": None}}
    assert recovery._decode_wire(raw, "extract", ["language"]) == reply({})


@pytest.mark.parametrize("operation,raw,reason", [
    ("extract", {"uncertain": False, "decisions": {}}, "missing_or_extra_fields"),
    ("recover", {"uncertain": False, "decisions": {"database": None}}, "invalid_value_type"),
    ("recover", {"uncertain": True, "decisions": {"database": "PostgreSQL"}}, "model_uncertain"),
    ("recover", {"uncertain": False, "decisions": {"database": "PostgreSQL", "extra": "x"}}, "missing_or_extra_fields"),
])
def test_wire_rejects_invalid_output(operation, raw, reason):
    with pytest.raises(recovery.ReplyProblem, match=reason):
        recovery._decode_wire(raw, operation, ["database"])


def test_empty_state_needs_no_model():
    model, calls = scripted()
    result = recover({}, "Use PostgreSQL for the database.", model=model)
    assert result["status"] == "consistent"
    assert result["extracted"] == {}
    assert not calls


def test_regeneration_gets_only_authorized_state():
    model, calls = scripted(reply({"database": "MongoDB"}), reply({"database": "PostgreSQL"}))
    result = recover({"database": "PostgreSQL"}, "Use MongoDB.", model=model)
    assert result["status"] == "recovered"
    assert calls[1] == ("recover", {"effective_state": {"database": "PostgreSQL"}})


def test_precise_mismatch_failure_still_warns():
    model, calls = scripted(reply({"database": "MongoDB"}), reply({"database": "MongoDB"}))
    result = recover({"database": "PostgreSQL"}, "Use MongoDB.", model=model)
    assert result["failure"] == "regeneration:corrected_state_mismatch"
    assert result["response"] == WARNING and len(calls) == 2


def test_live_adapter_uses_nullable_fields(monkeypatch):
    import json
    from src import llm

    def fake_gateway(messages, tools, **kwargs):
        from src.guard import RULE, FENCE

        assert tools == []
        assert RULE in messages[0]["content"]

        content = messages[1]["content"]

        assert content.startswith(FENCE + "\n")
        assert content.endswith("\n" + FENCE)

        payload = json.loads(
            content.removeprefix(
                FENCE + "\n"
            ).removesuffix(
                "\n" + FENCE
            )
        )

        assert payload["tracked_fields"] == ["language"]
        schema = kwargs["response_format"]["json_schema"]["schema"]
        props = schema["properties"]["decisions"]["properties"]
        assert props == {"language": {"type": ["string", "null"]}}
        return {"content": json.dumps({"uncertain": False, "decisions": {"language": None}})}

    monkeypatch.setattr(llm, "complete_tools", fake_gateway)
    result = recover({"language": "Python"}, "For testing, use pytest.")
    assert result["status"] == "consistent"
    assert result["extracted"] == {}


def test_duplicate_wire_keys_are_rejected():
    import json
    with pytest.raises(recovery.ReplyProblem, match="duplicate_json_key"):
        json.loads('{"database":"PostgreSQL","database":"MongoDB"}',
                   object_pairs_hook=recovery._unique_object)
