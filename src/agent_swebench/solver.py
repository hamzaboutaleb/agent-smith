"""Puts everything together to repair one bug."""

import sys
import time
from pathlib import Path
from tempfile import NamedTemporaryFile

from mcp import StdioServerParameters

from agent.llm import LLM
from agent.solution import SolutionOutput
from agent.solution_builder import build_solution
from agent.tool_agent import solve_with_tools
from agent_swebench.container import running_container
from agent_swebench.task import SWEBenchTaskInput
from agent_swebench.task_prompt import build_task_prompt

TOOL_SERVER = Path(__file__).parents[2] / "mcp_tools_swebench.py"

NOT_A_PATCH = (
    "Your answer is not a git patch. "
    "Repair the source code, then call final_answer(get_patch())."
)


def solve_bug(task: SWEBenchTaskInput, llm: LLM, max_steps: int) -> SolutionOutput:
    """Let the LLM repair the bug in a container, and return the file to hand in."""
    started = time.perf_counter()
    with running_container(task.docker_image) as container, NamedTemporaryFile("w") as script:
        script.write(task.eval_script)
        script.flush()  # the tool server reads this file from another process
        server = StdioServerParameters(
            command=sys.executable,
            args=[str(TOOL_SERVER)],
            env={"TESTBED_CONTAINER": container, "EVAL_SCRIPT_PATH": script.name},
        )
        result, system_prompt = solve_with_tools(
            build_task_prompt(task), server, llm, max_steps, _check_patch
        )
    total_time = time.perf_counter() - started
    return build_solution(task.instance_id, "swebench", result, system_prompt, total_time)


def _check_patch(answer: str) -> str | None:
    return None if "diff --git" in answer else NOT_A_PATCH
