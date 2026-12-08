import httpx
import pytest

from openai import APIStatusError
from src.llm import ProviderUnavailable, provider_call


@pytest.mark.parametrize(
    "status,retryable",
    [
        (400, False),
        (401, False),
        (403, False),
        (408, True),
        (429, True),
        (500, True),
        (502, True),
        (503, True),
        (504, True),
    ],
)
def test_provider_failure_classification(status, retryable):
    request = httpx.Request(
        "POST", "https://provider.invalid/chat"
    )

    error = APIStatusError(
        "SyntheticPrivateError987",
        response=httpx.Response(status, request=request),
        body=None,
    )

    def broken(**kwargs):
        raise error

    with pytest.raises(ProviderUnavailable) as caught:
        provider_call(broken)

    assert caught.value.retryable is retryable
    assert caught.value.status_code == status
    assert "SyntheticPrivateError987" not in str(caught.value)
    assert caught.value.__suppress_context__
