"""Connection between the sandbox and an MCP server."""

from collections.abc import AsyncGenerator, Generator
from contextlib import asynccontextmanager, contextmanager

from anyio import BrokenResourceError, ClosedResourceError
from anyio.from_thread import BlockingPortal, start_blocking_portal
from mcp import ClientSession, McpError, StdioServerParameters, Tool
from mcp.client.stdio import stdio_client
from mcp.types import TextContent

from sandbox.errors import ToolError


class ToolClient:
    """Talks to an MCP server from normal, non-async code."""

    def __init__(self, portal: BlockingPortal, session: ClientSession) -> None:
        self._portal = portal
        self._session = session

    def list_tools(self) -> list[Tool]:
        return self._portal.call(self._session.list_tools).tools

    def call_tool(self, name: str, arguments: dict[str, object]) -> str:
        """Run a tool and return its text. Raise ToolError if the tool failed."""
        try:
            result = self._portal.call(self._session.call_tool, name, arguments)
        except (McpError, BrokenResourceError, ClosedResourceError) as error:
            raise ToolError(f"The tool server did not answer: {error}") from error
        text = "\n".join(part.text for part in result.content if isinstance(part, TextContent))
        if result.isError:
            raise ToolError(text)
        return text


@contextmanager
def connect_to_tools(server: StdioServerParameters) -> Generator[ToolClient]:
    """Start the server, and stop it when the `with` block ends."""
    interruption: BaseException | None = None
    with start_blocking_portal() as portal:
        with portal.wrap_async_context_manager(_open_session(server)) as session:
            try:
                yield ToolClient(portal, session)
            except BaseException as error:  # anyio would hide it inside a group
                interruption = error
    if interruption:
        raise interruption


@asynccontextmanager
async def _open_session(server: StdioServerParameters) -> AsyncGenerator[ClientSession]:
    async with stdio_client(server) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            yield session
