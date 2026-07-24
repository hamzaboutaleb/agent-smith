"""Connection between the sandbox and an MCP server."""

from collections.abc import AsyncGenerator, Generator
from contextlib import asynccontextmanager, contextmanager

from anyio.from_thread import BlockingPortal, start_blocking_portal
from mcp import ClientSession, StdioServerParameters, Tool
from mcp.client.stdio import stdio_client


class ToolClient:
    """Talks to an MCP server from normal, non-async code."""

    def __init__(self, portal: BlockingPortal, session: ClientSession) -> None:
        self._portal = portal
        self._session = session

    def list_tools(self) -> list[Tool]:
        return self._portal.call(self._session.list_tools).tools


@contextmanager
def connect_to_tools(server: StdioServerParameters) -> Generator[ToolClient]:
    """Start the server, and stop it when the `with` block ends."""
    with start_blocking_portal() as portal:
        with portal.wrap_async_context_manager(_open_session(server)) as session:
            yield ToolClient(portal, session)


@asynccontextmanager
async def _open_session(server: StdioServerParameters) -> AsyncGenerator[ClientSession]:
    async with stdio_client(server) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            yield session
