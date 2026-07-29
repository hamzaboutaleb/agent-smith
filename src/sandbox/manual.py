"""Instructions that explain the sandbox to the LLM."""

from inspect import cleandoc
from textwrap import indent

from mcp import Tool
from mcp.types import Prompt, Resource

from sandbox.config import SandboxConfig

PYTHON_TYPES = {
    "string": "str",
    "integer": "int",
    "number": "float",
    "boolean": "bool",
    "array": "list",
    "object": "dict",
}
INTRODUCTION = """\
Your code runs in a Python sandbox. Variables are kept between runs.
Use print() to see a value."""
READ_RESOURCE = """\
read_resource(uri: str) -> str
    Return the text of one of these documents:"""
GET_PROMPT = """\
get_prompt(name: str, arguments: dict = {}) -> str
    Return the text of one of these prompts:"""
FINAL_ANSWER = """\
final_answer(answer: str)
    Give your final solution and finish the task."""


def build_manual(
    config: SandboxConfig, tools: list[Tool], resources: list[Resource], prompts: list[Prompt]
) -> str:
    """Describe the sandbox's rules and functions for the LLM."""
    functions = [_describe_tool(tool) for tool in tools]
    if resources:
        functions.append(_describe_resources(resources))
    if prompts:
        functions.append(_describe_prompts(prompts))
    functions.append(FINAL_ANSWER)
    return "\n\n".join(
        [INTRODUCTION, _describe_limits(config), "Functions you can call:", *functions]
    )


def _describe_limits(config: SandboxConfig) -> str:
    modules = dict.fromkeys(entry.removesuffix(".*") for entry in config.authorized_imports)
    return "\n".join([
        "Limits:",
        f"- Imports: {', '.join(modules)}",
        f"- Files: only inside {', '.join(config.allowed_directories)}",
        f"- {config.max_execution_time_seconds} seconds and {config.max_memory_mb} MB per run",
        "- No network",
    ])


def _describe_tool(tool: Tool) -> str:
    required = tool.inputSchema.get("required", [])
    parameters = ", ".join(
        _describe_parameter(name, schema, name in required)
        for name, schema in tool.inputSchema.get("properties", {}).items()
    )
    description = indent(cleandoc(tool.description or ""), "    ")
    return f"{tool.name}({parameters}) -> str\n{description}".rstrip()


def _describe_parameter(name: str, schema: dict, is_required: bool) -> str:
    description = f"{name}: {PYTHON_TYPES.get(schema.get('type'), 'object')}"
    return description if is_required else f"{description} = {schema.get('default')!r}"


def _describe_resources(resources: list[Resource]) -> str:
    documents = [f"    - {item.uri}: {item.description or item.name}" for item in resources]
    return "\n".join([READ_RESOURCE, *documents])


def _describe_prompts(prompts: list[Prompt]) -> str:
    return "\n".join([GET_PROMPT, *(f"    - {_describe_prompt(prompt)}" for prompt in prompts)])


def _describe_prompt(prompt: Prompt) -> str:
    blanks = ", ".join(argument.name for argument in prompt.arguments or [])
    call = f"{prompt.name}({blanks})"
    return f"{call}: {prompt.description}" if prompt.description else call
