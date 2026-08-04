"""The options of the command that solves an MBPP exercise."""

from argparse import ArgumentParser, Namespace
from pathlib import Path

DEFAULT_MAX_ITERATIONS = 10  # the limit of the evaluation


def read_arguments() -> Namespace:
    parser = ArgumentParser(prog="agent_mbpp", description="Solve one MBPP exercise.")
    parser.add_argument("--task-file", type=Path, required=True, help="exercise to solve")
    parser.add_argument("--output", type=Path, required=True, help="where to save the solution")
    parser.add_argument("--model-name", required=True, help="LLM to use")
    parser.add_argument("--provider-url", required=True, help="address of the LLM service")
    parser.add_argument(
        "--max-iterations",
        type=int,
        default=DEFAULT_MAX_ITERATIONS,
        help="how many steps the agent may use (default: %(default)s)",
    )
    parser.add_argument(
        "--reasoning-effort",
        help='how much the LLM thinks before it answers, such as "low" (default: its own choice)',
    )
    return parser.parse_args()
