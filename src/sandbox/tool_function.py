"""Functions that let sandboxed code call tools running outside the sandbox."""

import json
from collections.abc import Callable

from sandbox.errors import ToolError
from sandbox.message import Message, MessageKind
from sandbox.message_channel import MessageChannel


def build_tool_function(
    name: str, parameters: list[str], channel: MessageChannel
) -> Callable[..., str]:
    """Return a function that asks the sandbox to run the real tool."""

    def call_tool(*args: object, **kwargs: object) -> str:
        if len(args) > len(parameters):
            raise TypeError(f"{name}() takes {len(parameters)} arguments, but {len(args)} were given")
        arguments = {**dict(zip(parameters, args)), **kwargs}
        request = json.dumps({"name": name, "arguments": arguments})
        channel.send(Message(kind=MessageKind.TOOL_CALL, text=request))
        reply = channel.receive()
        if reply.kind is MessageKind.TOOL_ERROR:
            raise ToolError(reply.text)
        return reply.text

    return call_tool
