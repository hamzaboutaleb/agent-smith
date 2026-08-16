import httpx2
import pytest
from openai import APIConnectionError, RateLimitError

from agent.llm import LLMReply
from agent.retrying_llm import WAITING_TIMES, RetryingLLM


REQUEST = httpx2.Request("POST", "https://llm.test")


class BusyLLM:
    """Fails a number of times before it answers."""

    def __init__(self, failures, error=APIConnectionError(request=REQUEST)):
        self._failures = failures
        self._error = error

    def complete(self, messages):
        if self._failures > 0:
            self._failures -= 1
            raise self._error
        return LLMReply(text="391", input_tokens=10, output_tokens=5)


def test_busy_llm_is_asked_again():
    waited = []

    reply = RetryingLLM(BusyLLM(failures=2), wait=waited.append).complete([])

    assert (reply.text, reply.retries) == ("391", 2)
    assert waited == [2, 4]


def test_error_comes_out_after_the_last_attempt():
    waited = []
    llm = RetryingLLM(BusyLLM(failures=100), wait=waited.append)

    with pytest.raises(APIConnectionError):
        llm.complete([])

    assert waited == list(WAITING_TIMES)


def limit_error(seconds):
    response = httpx2.Response(429, headers={"retry-after": seconds}, request=REQUEST)
    return RateLimitError("limit reached", response=response, body=None)


def test_service_decides_how_long_to_wait():
    waited = []

    RetryingLLM(BusyLLM(1, limit_error("26")), wait=waited.append).complete([])

    assert waited == [26]


def test_too_long_wait_is_refused():
    waited = []

    with pytest.raises(RateLimitError):
        RetryingLLM(BusyLLM(1, limit_error("3600")), wait=waited.append).complete([])

    assert waited == []
