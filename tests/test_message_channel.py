import multiprocessing

import pytest
from pydantic import ValidationError

from sandbox.message import Message, MessageKind
from sandbox.message_channel import MessageChannel


@pytest.mark.parametrize(
    ("sent", "received"),
    [("é ✓", "é ✓"), ("", ""), ("\ud800", "\\ud800")],
)
def test_message_arrives_on_the_other_side(sent, received):
    first, second = map(MessageChannel, multiprocessing.Pipe())

    first.send(Message(kind=MessageKind.OUTPUT, text=sent))

    assert second.receive() == Message(kind=MessageKind.OUTPUT, text=received)


@pytest.mark.parametrize("data", [b"not json", b'{"kind": "unknown", "text": ""}'])
def test_invalid_message_is_refused(data):
    connection, other_side = multiprocessing.Pipe()
    connection.send_bytes(data)

    with pytest.raises(ValidationError):
        MessageChannel(other_side).receive()
