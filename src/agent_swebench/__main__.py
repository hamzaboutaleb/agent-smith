"""Command that repairs one SWE-bench bug: python -m agent_swebench."""

from agent.command import run_command
from agent_swebench.solver import solve_bug
from agent_swebench.task import SWEBenchTaskInput

MAX_ITERATIONS = 30  # the limit of the evaluation


def main() -> None:
    run_command("agent_swebench", SWEBenchTaskInput, solve_bug, MAX_ITERATIONS)


if __name__ == "__main__":
    main()
