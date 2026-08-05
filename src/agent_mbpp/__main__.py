"""Command that solves one MBPP exercise: python -m agent_mbpp."""

import sys

from openai import OpenAI

from agent.api_keys import GENERAL_VARIABLE, name_key_variable, read_api_keys
from agent.chat_completions import ChatCompletionsLLM
from agent.retrying_llm import RetryingLLM
from agent.rotating_llm import RotatingLLM
from agent.solution import SolutionOutput
from agent_mbpp.arguments import read_arguments
from agent_mbpp.solver import solve_exercise
from agent_mbpp.task import MBPPTaskInput


def main() -> None:
    arguments = read_arguments()
    keys = read_api_keys(arguments.provider_url)
    if not keys:
        variable = name_key_variable(arguments.provider_url)
        sys.exit(f"agent_mbpp: error: set the variable {variable} or {GENERAL_VARIABLE}")
    task = MBPPTaskInput.model_validate_json(arguments.task_file.read_text())
    clients = [OpenAI(base_url=arguments.provider_url, api_key=key) for key in keys]
    llms = [
        ChatCompletionsLLM(client, arguments.model_name, arguments.reasoning_effort)
        for client in clients
    ]
    llm = RetryingLLM(RotatingLLM(llms))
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
