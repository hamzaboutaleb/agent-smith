"""What the agent needs from any LLM."""

from typing import Literal, Protocol

from pydantic import BaseModel


class ChatMessage(BaseModel):
    """One message of the conversation with the LLM."""

    role: Literal["system", "user", "assistant"]
    content: str


class LLM(Protocol):
    """Anything that can continue a conversation."""

    def complete(self, messages: list[ChatMessage]) -> str:
        """Return the model's reply to the conversation."""
