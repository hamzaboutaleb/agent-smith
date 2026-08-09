"""Tools that help the agent repair SWE-bench bugs."""

import os
import subprocess

from mcp.server.fastmcp import FastMCP

TESTBED = os.environ.get("TESTBED_PATH", "/testbed")

server = FastMCP("swebench")


@server.tool()
def run_command(command: str, workdir: str = TESTBED) -> str:
    """Run a shell command. Return its exit code, stdout and stderr."""
    result = subprocess.run(
        ["bash", "-c", command],
        cwd=workdir,
        stdin=subprocess.DEVNULL,  # our own stdin carries the MCP messages
        capture_output=True,
        text=True,
        errors="replace",
    )
    return f"exit code: {result.returncode}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"


if __name__ == "__main__":
    server.run()
