"""Tools that help the agent repair SWE-bench bugs."""

import os
import subprocess

from mcp.server.fastmcp import FastMCP

TESTBED = os.environ.get("TESTBED_PATH", "/testbed")
CONTAINER = os.environ.get("TESTBED_CONTAINER")

server = FastMCP("swebench")


@server.tool()
def read_file(filepath: str, start_line: int = 1, end_line: int | None = None) -> str:
    """Read the lines of a file, from start_line to end_line, with their numbers."""
    lines = _get_output(["cat", "--", filepath]).removesuffix("\n").split("\n")
    numbered = [f"{number}: {line}" for number, line in enumerate(lines, start=1)]
    return "\n".join(numbered[max(start_line, 1) - 1 : end_line])


@server.tool()
def run_command(command: str, workdir: str = TESTBED) -> str:
    """Run a shell command. Return its exit code, stdout and stderr."""
    result = _run(["bash", "-c", command], workdir)
    return f"exit code: {result.returncode}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"


def _get_output(command: list[str]) -> str:
    """Run a command in the testbed and return its output, or raise its error."""
    result = _run(command, TESTBED)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())
    return result.stdout


def _run(command: list[str], workdir: str) -> subprocess.CompletedProcess[str]:
    """Run a command inside the container if there is one, or directly."""
    if CONTAINER:
        command = ["docker", "exec", "--workdir", workdir, CONTAINER, *command]
    return subprocess.run(
        command,
        cwd=None if CONTAINER else workdir,
        stdin=subprocess.DEVNULL,  # our own stdin carries the MCP messages
        capture_output=True,
        text=True,
        errors="replace",
    )


if __name__ == "__main__":
    server.run()
