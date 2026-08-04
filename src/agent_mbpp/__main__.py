"""Command that solves one MBPP exercise: python -m agent_mbpp."""

import os
import sys

from openai import OpenAI

from agent.chat_completions import ChatCompletionsLLM
from agent.retrying_llm import RetryingLLM
from agent.solution import SolutionOutput
from agent_mbpp.arguments import read_arguments
from agent_mbpp.solver import solve_exercise
from agent_mbpp.task import MBPPTaskInput

API_KEY_VARIABLE = "OPENROUTER_API_KEY"


def main() -> None:
    arguments = read_arguments()
    api_key = os.environ.get(API_KEY_VARIABLE)
    if not api_key:
        sys.exit(f"agent_mbpp: error: set the environment variable {API_KEY_VARIABLE}")
    task = MBPPTaskInput.model_validate_json(arguments.task_file.read_text())
    client = OpenAI(base_url=arguments.provider_url, api_key=api_key)
    llm = RetryingLLM(
        ChatCompletionsLLM(client, arguments.model_name, arguments.reasoning_effort)
    )
    solution = solve_exercise(task, llm, arguments.max_iterations)
    arguments.output.write_text(solution.model_dump_json(indent=2))
    print(_summarize(solution))
    print(f"Saved in {arguments.output}")


def _summarize(solution: SolutionOutput) -> str:
    outcome = "Solved." if solution.success else f"Not solved: {solution.error}"
    return (
        f"{outcome}\n"
        f"Steps: {solution.iterations}, seconds: {solution.total_time_seconds:.0f}, "
        f"input tokens: {solution.total_input_tokens}, "
        f"output tokens: {solution.total_output_tokens}"
    )


if __name__ == "__main__":
    main()
