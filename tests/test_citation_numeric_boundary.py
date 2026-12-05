"""Regression tests for citation boundaries before numbers."""

import pytest

from src.answer import Reply, check_citations


@pytest.mark.parametrize("text", [
    "AWS is our provider.1 terminal interface is planned [1].",
    "AWS is our provider!1 terminal interface is planned [1].",
    "AWS is our provider?1 terminal interface is planned [1].",
])
def test_uncited_claim_before_number_is_rejected(text):
    reply = Reply(
        answer=text,
        citations=[1],
        grounded=True,
    )

    problem = check_citations(reply, n_sources=1)

    assert problem is not None
    assert "uncited sentence" in problem


@pytest.mark.parametrize("text", [
    "The score is 0.85 [1].",
    "The target is 85% [1].",
    "The MVP uses a terminal [1].",
    "The MVP uses a terminal [1].1 interface is planned [1].",
])
def test_valid_numeric_citations_remain_accepted(text):
    reply = Reply(
        answer=text,
        citations=[1],
        grounded=True,
    )

    assert check_citations(reply, n_sources=1) is None
