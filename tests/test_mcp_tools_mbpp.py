import json

import pytest

from mcp_tools_mbpp import run_tests

TESTS = ["assert double(2) == 4", "assert double(5) == 10"]


def test_correct_solution_passes():
    result = json.loads(run_tests("def double(n): return n * 2", TESTS))

    assert result == {"success": True, "output": "All tests passed (2)."}


@pytest.mark.parametrize(
    ("code", "explanation"),
    [
        ("def double(n): return n + 2", "Test failed: assert double(5) == 10"),
        ("def double(n) return n * 2", "SyntaxError"),
        ("def other(n): return n * 2", "NameError: name 'double' is not defined"),
        ("exit()", "The code called exit()."),
    ],
)
def test_bad_solution_fails_with_an_explanation(code, explanation):
    result = json.loads(run_tests(code, TESTS))

    assert result["success"] is False
    assert explanation in result["output"]
