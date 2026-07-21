"""Safe communication between the sandbox and its worker process."""

from multiprocessing.connection import Connection

from sandbox.message import Message


class MessageChannel:
    """Exchanges messages as JSON text, never as Python objects.

    Receiving Python objects would let the worker run functions in our process.
    """

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def send(self, message: Message) -> None:
        valid_text = message.text.encode(errors="backslashreplace").decode()
        valid_message = message.model_copy(update={"text": valid_text})
        self._connection.send_bytes(valid_message.model_dump_json().encode())

    def receive(self) -> Message:
        return Message.model_validate_json(self._connection.recv_bytes())

    def wait(self, seconds: float) -> bool:
        """Return whether a message arrived before the time ran out."""
        return self._connection.poll(seconds)

    def close(self) -> None:
        self._connection.close()
