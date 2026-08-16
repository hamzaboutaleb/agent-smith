"""Asks an LLM again when its service is busy."""

import time
from collections.abc import Callable

from openai import APIConnectionError, APIError, APIStatusError, InternalServerError, RateLimitError

from agent.llm import LLM, ChatMessage, LLMReply

TEMPORARY_ERRORS = (RateLimitError, APIConnectionError, InternalServerError)
WAITING_TIMES = (2, 4, 8, 16, 32)  # seconds, unless the service asks for another time
LONGEST_WAIT = 60  # seconds


class RetryingLLM:
    """Wraps another LLM, and waits after each failed attempt."""

    def __init__(self, llm: LLM, wait: Callable[[float], None] = time.sleep) -> None:
        self._llm = llm
        self._wait = wait

    def complete(self, messages: list[ChatMessage]) -> LLMReply:
        for retries, seconds in enumerate(WAITING_TIMES):
            try:
                return self._ask(messages, retries)
            except TEMPORARY_ERRORS as error:
                seconds = _read_waiting_time(error) or seconds
                if seconds > LONGEST_WAIT:
                    raise
                self._wait(seconds)
        return self._ask(messages, len(WAITING_TIMES))

    def _ask(self, messages: list[ChatMessage], retries: int) -> LLMReply:
        reply = self._llm.complete(messages)
        return reply.model_copy(update={"retries": retries + reply.retries})


def _read_waiting_time(error: APIError) -> int | None:
    """Return how many seconds the service asks us to wait, if it says so."""
    if not isinstance(error, APIStatusError):
        return None  # a lost connection has no response
    seconds = error.response.headers.get("retry-after", "")
    return int(seconds) if seconds.isdecimal() else None
