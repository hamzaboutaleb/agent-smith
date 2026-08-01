"""The exercise that the agent receives."""

from pydantic import BaseModel, Field


class MBPPTaskInput(BaseModel):
    """One exercise of the MBPP benchmark."""

    task_id: int
    task_definition: str
    function_definition: str
    test_imports: list[str] = Field(default_factory=list)
    test_list: list[str] = Field(default_factory=list)
