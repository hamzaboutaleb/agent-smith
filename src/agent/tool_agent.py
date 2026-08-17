"""Connects the agent to a tool server."""

from contextlib import closing

from mcp import StdioServerParameters
from mcp.client.stdio import stdio_client

from agent.agent import Agent, AgentResult, AnswerCheck
from agent.llm import LLM
from agent.system_prompt import build_system_prompt
from sandbox.config import SandboxConfig
from sandbox.manual import build_manual
from sandbox.sandbox import Sandbox
from sandbox.tool_client import connect_to_tools


def solve_with_tools(
    prompt: str,
    server: StdioServerParameters,
    llm: LLM,
    max_steps: int,
    check_answer: AnswerCheck = lambda answer: None,
) -> tuple[AgentResult, str]:
    """Let the LLM solve a task with the tools of an MCP server.

    Return its result and the system prompt it received.
    """
    config = SandboxConfig()
    with connect_to_tools(stdio_client(server)) as client:
        manual = build_manual(
            config, client.list_tools(), client.list_resources(), client.list_prompts()
        )
        system_prompt = build_system_prompt(manual)
        with closing(Sandbox(config, client)) as sandbox:
            agent = Agent(llm, sandbox, system_prompt, check_answer)
            result = agent.solve(prompt, max_steps)
    return result, system_prompt
