"""Connection between the sandbox and an MCP server."""

from collections.abc import AsyncGenerator, Generator
from contextlib import AbstractAsyncContextManager, asynccontextmanager, contextmanager

from anyio import BrokenResourceError, ClosedResourceError
from anyio.from_thread import BlockingPortal, start_blocking_portal
from mcp import ClientSession, McpError, Tool
from mcp.types import TextContent

from sandbox.errors import ToolError

Transport = AbstractAsyncContextManager[tuple]  # opens the streams to read from and write to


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
def connect_to_tools(transport: Transport) -> Generator[ToolClient]:
    """Open the connection, and close it when the `with` block ends."""
    interruption: BaseException | None = None
    with start_blocking_portal() as portal:
        with portal.wrap_async_context_manager(_open_session(transport)) as session:
            try:
                yield ToolClient(portal, session)
            except BaseException as error:  # anyio would hide it inside a group
                interruption = error
    if interruption:
        raise interruption


@asynccontextmanager
async def _open_session(transport: Transport) -> AsyncGenerator[ClientSession]:
    async with transport as (reader, writer, *_):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            yield session
