"""Tools that help the agent solve MBPP tasks."""

import json

from mcp.server.fastmcp import FastMCP

from sandbox.config import SandboxConfig
from sandbox.sandbox import Sandbox

PASSED = "passed"
NO_TESTS = "No tests were given. Pass them as a list of texts."

server = FastMCP("mbpp")


@server.tool()
def run_tests(code: str, test_list: list[str]) -> str:
    """Run a solution against assertions. Return JSON with `success` and `output`."""
    sandbox = Sandbox(SandboxConfig())
    try:
        problem = _find_problem(sandbox, code, test_list)
    except SystemExit:
        problem = "The code called exit()."
    finally:
        sandbox.close()
    output = problem or f"All tests passed ({len(test_list)})."
    return json.dumps({"success": problem is None, "output": output})


def _find_problem(sandbox: Sandbox, code: str, test_list: list[str]) -> str | None:
    """Return why the solution fails, or None if every test passes."""
    if not test_list:
        return NO_TESTS
    error = _run_and_get_error(sandbox, code)
    if error is not None:
        return f"The solution does not run.\n{error}"
    for test in test_list:
        error = _run_and_get_error(sandbox, test)
        if error is not None:
            return f"Test failed: {test}\n{error}"
    return None


def _run_and_get_error(sandbox: Sandbox, code: str) -> str | None:
    """Return the output if the code stopped before its end, or None if it did not."""
    result = sandbox.run(f"{code}\nfinal_answer({PASSED!r})")
    return None if result.final_answer == PASSED else result.output


if __name__ == "__main__":
    server.run()
