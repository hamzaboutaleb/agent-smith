"""What the agent needs from any LLM."""

from typing import Literal, Protocol

from pydantic import BaseModel


class ChatMessage(BaseModel):
    """One message of the conversation with the LLM."""

    role: Literal["system", "user", "assistant"]
    content: str


class LLMReply(BaseModel):
    """What the LLM wrote, and how many tokens it used."""

    text: str
    input_tokens: int
    output_tokens: int


class LLM(Protocol):
    """Anything that can continue a conversation."""

    def complete(self, messages: list[ChatMessage]) -> LLMReply:
        """Return the model's reply to the conversation."""
