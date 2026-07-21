"""Safe communication between the sandbox and its worker process."""

from multiprocessing.connection import Connection


class TextChannel:
    """Exchanges plain text through a pipe, never Python objects.

    Receiving Python objects would let the worker run functions in our process.
    """

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def send(self, text: str) -> None:
        self._connection.send_bytes(text.encode(errors="backslashreplace"))

    def receive(self) -> str:
        return self._connection.recv_bytes().decode(errors="replace")

    def wait(self, seconds: float) -> bool:
        """Return whether a message arrived before the time ran out."""
        return self._connection.poll(seconds)

    def close(self) -> None:
        self._connection.close()
