"""Puts everything together to solve one exercise."""

import sys
import time
from contextlib import closing
from pathlib import Path

from mcp import StdioServerParameters
from mcp.client.stdio import stdio_client

from agent.agent import Agent
from agent.llm import LLM
from agent.solution import SolutionOutput
from agent.solution_builder import build_solution
from agent.system_prompt import build_system_prompt
from agent_mbpp.task import MBPPTaskInput
from agent_mbpp.task_prompt import build_task_prompt
from sandbox.config import SandboxConfig
from sandbox.manual import build_manual
from sandbox.sandbox import Sandbox
from sandbox.tool_client import connect_to_tools

TOOL_SERVER = Path(__file__).parents[2] / "mcp_tools_mbpp.py"


def solve_exercise(task: MBPPTaskInput, llm: LLM, max_steps: int) -> SolutionOutput:
    """Let the LLM solve the exercise, and return the file to hand in."""
    started = time.perf_counter()
    config = SandboxConfig()
    server = StdioServerParameters(command=sys.executable, args=[str(TOOL_SERVER)])
    with connect_to_tools(stdio_client(server)) as client:
        manual = build_manual(
            config, client.list_tools(), client.list_resources(), client.list_prompts()
        )
        system_prompt = build_system_prompt(manual)
        with closing(Sandbox(config, client)) as sandbox:
            agent = Agent(llm, sandbox, system_prompt)
            result = agent.solve(build_task_prompt(task), max_steps)
    total_time = time.perf_counter() - started
    return build_solution(str(task.task_id), "mbpp", result, system_prompt, total_time)
