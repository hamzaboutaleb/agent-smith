"""Turns the result of the agent into the file it hands in."""

from agent.agent import AgentResult
from agent.solution import SolutionOutput


def build_solution(
    task_id: str, benchmark: str, result: AgentResult, system_prompt: str, total_time: float
) -> SolutionOutput:
    """Fill in the answer, the steps and their totals. The time is in seconds."""
    steps = result.steps
    solved = result.final_answer is not None
    reason = result.error or f"No final answer after {len(steps)} steps."
    return SolutionOutput(
        task_id=task_id,
        benchmark=benchmark,
        success=solved,
        solution=result.final_answer or "",
        iterations=len(steps),
        total_requests=sum(1 + step.retries for step in steps),
        total_input_tokens=sum(step.input_tokens for step in steps),
        total_output_tokens=sum(step.output_tokens for step in steps),
        total_time_seconds=total_time,
        steps=steps,
        system_prompt=system_prompt,
        error=None if solved else reason,
    )
