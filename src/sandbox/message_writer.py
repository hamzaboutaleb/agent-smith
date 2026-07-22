"""Sends printed text to the sandbox while code is still running."""

import io

from sandbox.message import Message, MessageKind
from sandbox.message_channel import MessageChannel


class MessageWriter(io.TextIOBase):
    """A text stream that sends everything written to it as output messages."""

    def __init__(self, channel: MessageChannel) -> None:
        self._channel = channel

    def write(self, text: str) -> int:
        self._channel.send(Message(kind=MessageKind.OUTPUT, text=text))
        return len(text)
