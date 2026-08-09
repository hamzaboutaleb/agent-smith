"""Tools that help the agent repair SWE-bench bugs."""

import os
import subprocess

from mcp.server.fastmcp import FastMCP

TESTBED = os.environ.get("TESTBED_PATH", "/testbed")
CONTAINER = os.environ.get("TESTBED_CONTAINER")

server = FastMCP("swebench")


@server.tool()
def run_command(command: str, workdir: str = TESTBED) -> str:
    """Run a shell command. Return its exit code, stdout and stderr."""
    result = _run(["bash", "-c", command], workdir)
    return f"exit code: {result.returncode}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"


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
