"""Shares the work between several API keys."""

from openai import RateLimitError

from agent.llm import LLM, ChatMessage, LLMReply


class RotatingLLM:
    """Holds one LLM per API key, and moves to the next one when a limit is reached."""

    def __init__(self, llms: list[LLM]) -> None:
        self._llms = llms
        self._current = 0

    def complete(self, messages: list[ChatMessage]) -> LLMReply:
        """Ask with the current key. Try each other key once if a limit is reached."""
        for refused in range(len(self._llms)):
            try:
                reply = self._llms[self._current].complete(messages)
                return reply.model_copy(update={"retries": refused})
            except RateLimitError as error:
                self._current = (self._current + 1) % len(self._llms)
                last_error = error
        raise last_error
