import httpx2
from openai import RateLimitError

from agent.llm import LLMReply
from agent.retrying_llm import RetryingLLM
from agent.rotating_llm import RotatingLLM

RESPONSE = httpx2.Response(429, request=httpx2.Request("POST", "https://llm.test"))


class EmptyKey:
    def complete(self, messages):
        raise RateLimitError("limit reached", response=RESPONSE, body=None)


class WorkingKey:
    def complete(self, messages):
        return LLMReply(text="391", input_tokens=10, output_tokens=5)


def test_next_key_is_used_when_a_limit_is_reached():
    keys = RotatingLLM([EmptyKey(), EmptyKey(), WorkingKey()])
    waited = []
    llm = RetryingLLM(keys, wait=waited.append)

    first, second = llm.complete([]), llm.complete([])

    assert (first.text, first.retries) == ("391", 2)
    assert second.retries == 0  # the working key stays in use
    assert waited == []
