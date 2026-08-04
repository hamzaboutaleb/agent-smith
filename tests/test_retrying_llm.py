import httpx2
import pytest
from openai import APIConnectionError

from agent.llm import LLMReply
from agent.retrying_llm import WAITING_TIMES, RetryingLLM


REQUEST = httpx2.Request("POST", "https://llm.test")


class BusyLLM:
    """Fails a number of times before it answers."""

    def __init__(self, failures):
        self._failures = failures

    def complete(self, messages):
        if self._failures > 0:
            self._failures -= 1
            raise APIConnectionError(request=REQUEST)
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
