"""The command line that all agents share."""

import logging
import sys
from argparse import Namespace
from collections.abc import Callable
from typing import TypeVar

from openai import OpenAI
from pydantic import BaseModel

from agent.api_keys import GENERAL_VARIABLE, name_key_variable, read_api_keys
from agent.arguments import read_arguments
from agent.chat_completions import ChatCompletionsLLM
from agent.llm import LLM
from agent.retrying_llm import RetryingLLM
from agent.rotating_llm import RotatingLLM
from agent.solution import SolutionOutput

Task = TypeVar("Task", bound=BaseModel)


def run_command(
    program: str,
    task_type: type[Task],
    solve: Callable[[Task, LLM, int], SolutionOutput],
    max_iterations: int,
) -> None:
    """Read the options, solve the task, and save the solution."""
    arguments = read_arguments(program, max_iterations)
    if arguments.debug:
        logging.basicConfig(format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
        logging.getLogger("agent").setLevel(logging.DEBUG)  # only ours, not every library
    llm = _connect(program, arguments)
    task = task_type.model_validate_json(arguments.task_file.read_text())
    solution = solve(task, llm, arguments.max_iterations)
    arguments.output.write_text(solution.model_dump_json(indent=2))
    print(_summarize(solution))
    print(f"Saved in {arguments.output}")


def _connect(program: str, arguments: Namespace) -> LLM:
    """Build an LLM that uses all API keys and tries again after an error."""
    keys = read_api_keys(arguments.provider_url)
    if not keys:
        variable = name_key_variable(arguments.provider_url)
        sys.exit(f"{program}: error: set the variable {variable} or {GENERAL_VARIABLE}")
    clients = [OpenAI(base_url=arguments.provider_url, api_key=key) for key in keys]
    llms = [
        ChatCompletionsLLM(client, arguments.model_name, arguments.reasoning_effort)
        for client in clients
    ]
    return RetryingLLM(RotatingLLM(llms))


def _summarize(solution: SolutionOutput) -> str:
    outcome = "Solved." if solution.success else f"Not solved: {solution.error}"
    return (
        f"{outcome}\n"
        f"Steps: {solution.iterations}, seconds: {solution.total_time_seconds:.0f}, "
        f"input tokens: {solution.total_input_tokens}, "
        f"output tokens: {solution.total_output_tokens}"
    )
