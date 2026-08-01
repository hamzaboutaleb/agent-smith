"""The file that the agent hands in, in the format of the evaluation."""

from datetime import datetime

from pydantic import BaseModel, Field


def _now() -> str:
    return datetime.now().isoformat()


class StepMetrics(BaseModel):
    """One step: the LLM wrote a reply, and the sandbox ran its code."""

    step: int  # the first step is 1
    input_tokens: int
    output_tokens: int
    request_time_ms: float
    timestamp: str = Field(default_factory=_now)
    api_url: str = ""
    model_name: str = ""
    llm_output: str = ""
    sandbox_input: str = ""
    sandbox_output: str = ""
    retries: int = 0


class SolutionOutput(BaseModel):
    """The solution of a task, and how the agent found it."""

    task_id: str
    benchmark: str  # "mbpp" or "swebench"
    success: bool  # whether the agent believes it solved the task
    solution: str
    iterations: int
    total_requests: int  # including the retries
    total_input_tokens: int
    total_output_tokens: int
    total_time_seconds: float
    steps: list[StepMetrics] = Field(default_factory=list)
    system_prompt: str = ""
    error: str | None = None
    timestamp: str = Field(default_factory=_now)
