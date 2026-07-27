"""Command that lets a person type code and run it in the sandbox."""

import ast
import shlex
import sys
from argparse import ArgumentParser, ArgumentTypeError, Namespace
from codeop import compile_command
from contextlib import ExitStack, closing
from pathlib import Path

from mcp import StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamable_http_client
from pydantic import ValidationError

from sandbox.config import SandboxConfig
from sandbox.result import SandboxResult
from sandbox.sandbox import Sandbox
from sandbox.tool_client import ToolClient, Transport, connect_to_tools

FIRST_PROMPT = ">>> "
NEXT_PROMPT = "... "
EXIT_COMMAND = "exit"
SHOW_VALUE = "(lambda value: None if value is None else print(repr(value)))"


def main() -> None:
    arguments = _read_arguments()
    with ExitStack() as cleanup:  # closes the sandbox first, then the connection
        tool_client = _connect(arguments.transport, cleanup) if arguments.transport else None
        sandbox = cleanup.enter_context(closing(Sandbox(arguments.config, tool_client)))
        _run_prompt(sandbox)


def _run_prompt(sandbox: Sandbox) -> None:
    try:
        while (entry := _read_entry()) is not None:
            _show(sandbox.run(_show_value_of(entry)))
    except KeyboardInterrupt:
        print()


def _connect(transport: Transport, cleanup: ExitStack) -> ToolClient:
    """Connect to the tool server, and show which tools it offers."""
    try:
        tool_client = cleanup.enter_context(connect_to_tools(transport))
    except Exception:  # anyio hides the real error inside a group
        sys.exit("sandbox: error: cannot connect to the tool server")
    print("Tools:", ", ".join(tool.name for tool in tool_client.list_tools()))
    return tool_client


def _read_arguments() -> Namespace:
    parser = ArgumentParser(prog="sandbox", description=__doc__)
    parser.add_argument(
        "config",
        nargs="?",
        type=_load_config,
        default=SandboxConfig(),
        help="JSON file with the sandbox rules (default: the built-in rules)",
    )
    server = parser.add_mutually_exclusive_group()
    server.add_argument(
        "--mcp-stdio",
        dest="transport",
        type=_local_transport,
        metavar="COMMAND",
        help='command that starts a tool server, such as "python mcp_tools_mbpp.py"',
    )
    server.add_argument(
        "--mcp-server",
        dest="transport",
        type=streamable_http_client,
        metavar="URL",
        help="address of a running tool server, such as http://127.0.0.1:8000/mcp",
    )
    return parser.parse_args()


def _local_transport(text: str) -> Transport:
    """Read the command that starts a tool server on this computer."""
    try:
        command, *arguments = shlex.split(text)
    except ValueError as error:  # nothing to run, or a quote is never closed
        raise ArgumentTypeError(f"not a valid command: {text!r}") from error
    return stdio_client(StdioServerParameters(command=command, args=arguments))


def _load_config(path: str) -> SandboxConfig:
    try:
        return SandboxConfig.model_validate_json(Path(path).read_bytes())
    except OSError as error:
        raise ArgumentTypeError(f"cannot read {path}: {error.strerror}") from error
    except ValidationError as error:
        raise ArgumentTypeError(f"{path} is not valid: {_describe(error)}") from error


def _describe(error: ValidationError) -> str:
    """Return the problems on one line, each with the setting it is about."""
    return "; ".join(
        ": ".join([*map(str, problem["loc"]), problem["msg"]]) for problem in error.errors()
    )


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


def _show_value_of(code: str) -> str:
    """Make a lone expression print its value, like Python's own prompt does."""
    if not _is_expression(code):
        return code
    return f"{SHOW_VALUE}((\n{code}\n))"  # the line breaks keep a comment from hiding "))"


def _is_expression(code: str) -> bool:
    try:
        ast.parse(code, mode="eval")
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return False
    return True


def _show(result: SandboxResult) -> None:
    print(result.output, end="")
    if result.final_answer is not None:
        print(f"Final answer: {result.final_answer}")
