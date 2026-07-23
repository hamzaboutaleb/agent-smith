"""Messages exchanged between the sandbox and its worker process."""

from enum import Enum

from pydantic import BaseModel


class MessageKind(str, Enum):
    CODE = "code"
    OUTPUT = "output"
    FINAL_ANSWER = "final_answer"
    DONE = "done"


class Message(BaseModel):
    """One message: what it is, and its text."""

    kind: MessageKind
    text: str = ""
