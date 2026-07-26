"""Command that lets a person type code and run it in the sandbox."""

from codeop import compile_command

from sandbox.config import SandboxConfig
from sandbox.sandbox import Sandbox

FIRST_PROMPT = ">>> "
NEXT_PROMPT = "... "
EXIT_COMMAND = "exit"


def main() -> None:
    sandbox = Sandbox(SandboxConfig())
    try:
        while (entry := _read_entry()) is not None:
            print(sandbox.run(entry).output, end="")
    except KeyboardInterrupt:
        print()
    finally:
        sandbox.close()


def _read_entry() -> str | None:
    """Return the next complete piece of code, or None if the user leaves."""
    try:
        entry = input(FIRST_PROMPT)
        if entry.strip() == EXIT_COMMAND:
            return None
        while _is_unfinished(entry):
            entry += "\n" + input(NEXT_PROMPT)
        return entry
    except EOFError:
        print()
        return None


def _is_unfinished(code: str) -> bool:
    try:
        return compile_command(code) is None
    except (SyntaxError, ValueError, OverflowError):
        return False  # the sandbox will explain the error
