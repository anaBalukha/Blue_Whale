import pytest

from evals.measure import run


@pytest.mark.parametrize("mode", ["before", "after"])
def test_measurement_counts(mode, tmp_path):
    calls = []

    def fake_model(messages, tools, timeout, model):
        calls.append(model)

        return {
            "content": "Synthetic public help response",
            "tool_calls": [],
            "usage": {"cost_usd": 0.001},
        }

    output = tmp_path / mode

    report = run(
        mode,
        output,
        call=fake_model,
        pause=0,
    )

    assert report["requests"] == 10
    assert report["simulated_primary_failures"] == 3
    assert report["provider_attempts"] == 7
    assert report["successful_provider_calls"] == 7
    assert len(calls) == 7
    assert report["total_cost_usd"] == 0.007

    assert (output / "report.json").exists()

    if mode == "before":
        assert report["answered"] == 7
        assert report["errors_the_user_saw"] == 3

    else:
        assert report["answered"] == 10
        assert report["errors_the_user_saw"] == 0
        assert report["sorry_sentences"] == 0
        assert report["router"]["answered_by_a_fallback"] == 3
        assert report["router"]["answered_from_cache"] == 3
        assert (output / "router.jsonl").exists()
