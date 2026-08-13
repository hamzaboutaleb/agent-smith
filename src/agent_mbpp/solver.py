"""Puts everything together to solve one exercise."""

import sys
import time
from pathlib import Path

from mcp import StdioServerParameters

from agent.llm import LLM
from agent.solution import SolutionOutput
from agent.solution_builder import build_solution
from agent.tool_agent import solve_with_tools
from agent_mbpp.task import MBPPTaskInput
from agent_mbpp.task_prompt import build_task_prompt

TOOL_SERVER = Path(__file__).parents[2] / "mcp_tools_mbpp.py"


def solve_exercise(task: MBPPTaskInput, llm: LLM, max_steps: int) -> SolutionOutput:
    """Let the LLM solve the exercise, and return the file to hand in."""
    started = time.perf_counter()
    server = StdioServerParameters(command=sys.executable, args=[str(TOOL_SERVER)])
    result, system_prompt = solve_with_tools(build_task_prompt(task), server, llm, max_steps)
    total_time = time.perf_counter() - started
    return build_solution(str(task.task_id), "mbpp", result, system_prompt, total_time)
