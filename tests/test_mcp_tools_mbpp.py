import asyncio
import json
import sys

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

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


async def list_and_call_run_tests():
    server = StdioServerParameters(command=sys.executable, args=["mcp_tools_mbpp.py"])
    async with stdio_client(server) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            arguments = {"code": "def double(n): return n * 2", "test_list": TESTS}
            answer = await session.call_tool("run_tests", arguments)
            return [tool.name for tool in tools], json.loads(answer.content[0].text)


def test_run_tests_is_available_through_mcp():
    names, answer = asyncio.run(asyncio.wait_for(list_and_call_run_tests(), timeout=20))

    assert names == ["run_tests"]
    assert answer["success"] is True
