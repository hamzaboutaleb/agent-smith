"""What the sandbox gives back to its caller."""

from pydantic import BaseModel


class SandboxResult(BaseModel):
    """What happened when the sandbox ran a piece of code."""

    output: str
    final_answer: str | None = None
