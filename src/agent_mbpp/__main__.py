"""Command that solves one MBPP exercise: python -m agent_mbpp."""

from agent.command import run_command
from agent_mbpp.solver import solve_exercise
from agent_mbpp.task import MBPPTaskInput

MAX_ITERATIONS = 10  # the limit of the evaluation


def main() -> None:
    run_command("agent_mbpp", MBPPTaskInput, solve_exercise, MAX_ITERATIONS)


if __name__ == "__main__":
    main()
