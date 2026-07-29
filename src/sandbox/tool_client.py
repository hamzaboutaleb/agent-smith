"""Connection between the sandbox and an MCP server."""

from collections.abc import AsyncGenerator, Awaitable, Callable, Generator
from contextlib import AbstractAsyncContextManager, asynccontextmanager, contextmanager
from datetime import timedelta
from typing import TypeVar

from anyio import BrokenResourceError, ClosedResourceError
from anyio.from_thread import BlockingPortal, start_blocking_portal
from mcp import ClientSession, McpError, Tool
from mcp.types import Prompt, Resource, TextContent, TextResourceContents
from pydantic import AnyUrl, ValidationError

from sandbox.errors import ToolError

Answer = TypeVar("Answer")
Transport = AbstractAsyncContextManager[tuple]  # opens the streams to read from and write to

ANSWER_LIMIT = timedelta(seconds=30)
TOOL_LIMIT = timedelta(seconds=300)  # running the tests of a big project can take minutes


class ToolClient:
    """Talks to an MCP server from normal, non-async code."""

    def __init__(self, portal: BlockingPortal, session: ClientSession) -> None:
        self._portal = portal
        self._session = session

    def list_tools(self) -> list[Tool]:
        return self._ask(self._session.list_tools).tools

    def call_tool(self, name: str, arguments: dict[str, object]) -> str:
        """Run a tool and return its text. Raise ToolError if the tool failed."""
        result = self._ask(self._session.call_tool, name, arguments, TOOL_LIMIT)
        text = "\n".join(part.text for part in result.content if isinstance(part, TextContent))
        if result.isError:
            raise ToolError(text)
        return text

    def list_resources(self) -> list[Resource]:
        """Return the documents the server offers, if it has any."""
        if not self._session.get_server_capabilities().resources:
            return []
        return self._ask(self._session.list_resources).resources

    def read_resource(self, uri: str) -> str:
        """Return the text of a document. Raise ToolError if it cannot be read."""
        try:
            address = AnyUrl(uri)
        except ValidationError as error:
            raise ToolError(f"Not a valid resource address: {uri}") from error
        parts = self._ask(self._session.read_resource, address).contents
        if not all(isinstance(part, TextResourceContents) for part in parts):
            raise ToolError(f"This resource is not text: {uri}")
        return "\n".join(part.text for part in parts)

    def list_prompts(self) -> list[Prompt]:
        """Return the prompts the server offers, if it has any."""
        if not self._session.get_server_capabilities().prompts:
            return []
        return self._ask(self._session.list_prompts).prompts

    def get_prompt(self, name: str, arguments: dict[str, str]) -> str:
        """Return the text of a prompt, filled in with the arguments."""
        messages = self._ask(self._session.get_prompt, name, arguments).messages
        parts = [message.content for message in messages]
        return "\n".join(part.text for part in parts if isinstance(part, TextContent))

    def _ask(self, request: Callable[..., Awaitable[Answer]], *arguments: object) -> Answer:
        """Send a request to the server, and wait for its answer."""
        try:
            return self._portal.call(request, *arguments)
        except (McpError, BrokenResourceError, ClosedResourceError) as error:
            raise ToolError(f"Problem with the tool server: {error}") from error


@contextmanager
def connect_to_tools(transport: Transport) -> Generator[ToolClient]:
    """Open the connection, and close it when the `with` block ends."""
    opened = False
    interruption: BaseException | None = None
    try:
        with start_blocking_portal() as portal:
            with portal.wrap_async_context_manager(_open_session(transport)) as session:
                opened = True
                try:
                    yield ToolClient(portal, session)
                except BaseException as error:  # anyio would hide it inside a group
                    interruption = error
    except Exception:
        if not opened:
            raise  # once opened, only closing can fail, and the work is already done
    if interruption:
        raise interruption


@asynccontextmanager
async def _open_session(transport: Transport) -> AsyncGenerator[ClientSession]:
    async with transport as (reader, writer, *_):
        async with ClientSession(reader, writer, ANSWER_LIMIT) as session:
            await session.initialize()
            yield session
