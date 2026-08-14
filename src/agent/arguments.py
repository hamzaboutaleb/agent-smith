"""The options that the commands of all agents share."""

from argparse import ArgumentParser, Namespace
from pathlib import Path


def read_arguments(program: str, max_iterations: int) -> Namespace:
    """Read the options. `max_iterations` is the default number of steps."""
    parser = ArgumentParser(prog=program, description="Solve one task.")
    parser.add_argument("--task-file", type=Path, required=True, help="task to solve")
    parser.add_argument("--output", type=Path, required=True, help="where to save the solution")
    parser.add_argument("--model-name", required=True, help="LLM to use")
    parser.add_argument("--provider-url", required=True, help="address of the LLM service")
    parser.add_argument(
        "--max-iterations",
        type=int,
        default=max_iterations,
        help="how many steps the agent may use (default: %(default)s)",
    )
    parser.add_argument(
        "--reasoning-effort",
        help='how much the LLM thinks before it answers, such as "low" (default: its own choice)',
    )
    parser.add_argument(
        "--debug", action="store_true", help="show every step in the terminal while it happens"
    )
    return parser.parse_args()
