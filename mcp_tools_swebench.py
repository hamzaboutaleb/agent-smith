"""Tools that help the agent repair SWE-bench bugs."""

import ast
import os
import re
import subprocess
import sys
from functools import cache
from importlib.util import find_spec
from pathlib import Path

from mcp.server.fastmcp import FastMCP

TESTBED = os.environ.get("TESTBED_PATH", "/testbed")
CONTAINER = os.environ.get("TESTBED_CONTAINER")
PROJECT_ENVIRONMENT = "BASH_ENV=/root/.bashrc"  # bash then starts with the project's own Python
EVAL_SCRIPT_PATH = os.environ.get("EVAL_SCRIPT_PATH")
TESTS_START = "+ : '>>>>> Start Test Output'\n"  # the evaluation script prints these marks
TESTS_END = "+ : '>>>>> End Test Output'\n"
SCRIPT_IN_TESTBED = "/tmp/eval.sh"
GREP_FOUND_NOTHING = 1
TIME_LIMIT = 120  # seconds
STOPPED = f"\nThe command was stopped after {TIME_LIMIT} seconds."
KILLED = "\nThe command was killed: it ignored the time limit or used too much memory."
STOP_REASONS = {124: STOPPED, 137: KILLED}  # by exit code
REFERENCE_FINDER = Path(__file__).resolve().parent / "src/agent_swebench/reference_finder.py"
SUITCASE = "/opt/agent_tools"  # outside of the project, so it never gets into the patch

server = FastMCP("swebench")


@server.tool()
def read_file(filepath: str, start_line: int = 1, end_line: int | None = None) -> str:
    """Read the lines of a file, from start_line to end_line, with their numbers."""
    lines = _decode(_get_output(["cat", "--", filepath])).removesuffix("\n").split("\n")
    numbered = [f"{number}: {line}" for number, line in enumerate(lines, start=1)]
    return "\n".join(numbered[max(start_line, 1) - 1 : end_line])


@server.tool()
def edit_file(filepath: str, old_str: str, new_str: str) -> str:
    """Replace a text that appears exactly once in a file."""
    content = _get_output(["cat", "--", filepath])
    count = content.count(old_str.encode())
    if count != 1:
        raise ValueError(f"old_str must appear exactly once, but it appears {count} times")
    new_content = content.replace(old_str.encode(), new_str.encode())
    _get_output(["tee", "--", filepath], new_content)
    return f"{filepath} was changed.{_describe_syntax_error(filepath, new_content)}"


@server.tool()
def list_files(directory: str = ".", pattern: str = "*") -> str:
    """List the files in a directory and below whose names match a pattern."""
    command = ["find", directory, "-name", ".git", "-prune", "-o"]
    command += ["-type", "f", "-name", pattern, "-print"]
    return "\n".join(sorted(_decode(_get_output(command)).splitlines()))


@server.tool()
def search_code(pattern: str, file_pattern: str = "*") -> str:
    r"""Search for a regular expression, such as `def add\(`.

    file_pattern is a file name such as `*.py`, or the path of a file or directory.
    """
    place = TESTBED
    if "/" in file_pattern:
        place, file_pattern = os.path.normpath(os.path.join(TESTBED, file_pattern)), "*"
    command = ["grep", "-rnHIE", "--null", "--exclude-dir=.git", f"--include={file_pattern}"]
    command += ["-e", pattern, "--", place]
    output = _decode(_get_output(command, accepted_codes=(0, GREP_FOUND_NOTHING)))
    matches = [_format_match(line) for line in output.split("\n") if line]
    return "\n".join(matches) or "No matches found."


@server.tool()
def search_function_or_class_definition_in_code(name: str) -> str:
    """Find where a function or a class is defined. The name can start with def or class."""
    definition = re.match(r"\s*(?:(?:async\s+)?def\s+|class\s+)?(\w+)\s*(?:[(:]|$)", name)
    if not definition:
        raise ValueError(f"This is not the name of a function or a class: {name}")
    return search_code(rf"^\s*(async\s+)?(def|class)\s+{definition[1]}\b", "*.py")


@server.tool()
def find_references(name: str, filepath: str, line: int) -> str:
    """Find the uses of the name in this line. It can miss some in big projects."""
    command = [*_prepare_reference_finder(), name, filepath, str(line)]
    return _decode(_get_output(command)).strip() or "No uses found."


@server.tool()
def run_command(command: str, workdir: str = TESTBED) -> str:
    """Run a shell command. Return its exit code, stdout and stderr."""
    result = _run(["bash", "-c", command], workdir)
    stdout, stderr = _decode(result.stdout), _decode(result.stderr)
    return f"exit code: {result.returncode}\nstdout:\n{stdout}\nstderr:\n{stderr}"


def _describe_syntax_error(filepath: str, content: bytes) -> str:
    """Return a warning if this is a Python file that Python cannot read."""
    if not filepath.endswith(".py"):
        return ""
    try:
        ast.parse(content)
    except SyntaxError as error:
        return f"\nWarning: it has a syntax error now, in line {error.lineno}: {error.msg}"
    return ""


@server.tool()
def run_tests() -> str:
    """Run the evaluation script. Return what the tests printed."""
    if not EVAL_SCRIPT_PATH:
        raise RuntimeError("EVAL_SCRIPT_PATH is not set, so there is no evaluation script")
    _get_output(["tee", SCRIPT_IN_TESTBED], Path(EVAL_SCRIPT_PATH).read_bytes())
    output = run_command(f"bash {SCRIPT_IN_TESTBED} 2>&1")  # the marks are in stderr
    _, started, tests = output.partition(TESTS_START)
    return tests.partition(TESTS_END)[0] if started else output


@server.tool()
def get_patch() -> str:
    """Return the changes to tracked files as a git patch. New files are not included."""
    return _decode(_get_output(["git", "-c", "core.fileMode=false", "diff"]))


@cache
def _prepare_reference_finder() -> list[str]:
    """Copy the script and jedi into the container, and return how to start it."""
    if not CONTAINER:
        return [sys.executable, str(REFERENCE_FINDER)]
    _get_output(["mkdir", "-p", SUITCASE])
    libraries = [Path(find_spec(name).origin).parent for name in ("jedi", "parso")]
    for path in (REFERENCE_FINDER, *libraries):
        command = ["docker", "cp", str(path), f"{CONTAINER}:{SUITCASE}"]
        subprocess.run(command, check=True, capture_output=True)
    return ["python3", f"{SUITCASE}/{REFERENCE_FINDER.name}"]


def _format_match(line: str) -> str:
    """Turn a line of grep into `path:number content`."""
    path, match = line.split("\0", 1)
    number, content = match.split(":", 1)
    return f"{path}:{number} {content}"


def _get_output(
    command: list[str], stdin: bytes = b"", accepted_codes: tuple[int, ...] = (0,)
) -> bytes:
    """Run a command in the testbed and return its output, or raise its error."""
    result = _run(command, TESTBED, stdin)
    if result.returncode not in accepted_codes:
        raise RuntimeError(_decode(result.stderr).strip())
    return result.stdout


def _run(
    command: list[str], workdir: str, stdin: bytes = b""
) -> subprocess.CompletedProcess[bytes]:
    """Run a command inside the container if there is one, or directly."""
    # `timeout` also stops the command inside the container, unlike subprocess.run(timeout=...).
    command = ["timeout", "--kill-after=5", str(TIME_LIMIT), *command]
    if CONTAINER:
        options = ["--interactive", "--env", PROJECT_ENVIRONMENT, "--workdir", workdir]
        command = ["docker", "exec", *options, CONTAINER, *command]
    result = subprocess.run(
        command,
        cwd=None if CONTAINER else workdir,
        input=stdin,  # never our own stdin, because it carries the MCP messages
        capture_output=True,
    )
    result.stderr += STOP_REASONS.get(result.returncode, "").encode()
    return result


def _decode(output: bytes) -> str:
    return output.decode(errors="replace")


if __name__ == "__main__":
    server.run()
