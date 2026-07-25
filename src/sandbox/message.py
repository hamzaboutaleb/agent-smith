"""Messages exchanged between the sandbox and its worker process."""

from enum import Enum

from pydantic import BaseModel


class MessageKind(str, Enum):
    CODE = "code"
    OUTPUT = "output"
    FINAL_ANSWER = "final_answer"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    TOOL_ERROR = "tool_error"
    DONE = "done"


class Message(BaseModel):
    """One message: what it is, and its text."""

    kind: MessageKind
    text: str = ""


class ToolCall(BaseModel):
    """A request to run a tool."""

    name: str
    arguments: dict[str, object]
