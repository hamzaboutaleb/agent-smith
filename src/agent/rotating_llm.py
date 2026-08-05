"""Shares the work between several API keys."""

from openai import RateLimitError

from agent.llm import LLM, ChatMessage, LLMReply


class RotatingLLM:
    """Holds one LLM per API key, and moves to the next one when a limit is reached."""

    def __init__(self, llms: list[LLM]) -> None:
        self._llms = llms
        self._current = 0

    def complete(self, messages: list[ChatMessage]) -> LLMReply:
        """Ask the current LLM. After a limit error, the next call uses another one."""
        try:
            return self._llms[self._current].complete(messages)
        except RateLimitError:
            self._current = (self._current + 1) % len(self._llms)
            raise  # whoever asks again must count this request
