"""The sandbox used by the rest of the project."""

import multiprocessing
import time
from dataclasses import dataclass

from pydantic import ValidationError

from sandbox.config import SandboxConfig
from sandbox.limited_output import LimitedOutput
from sandbox.message import Message, MessageKind
from sandbox.message_channel import MessageChannel
from sandbox.result import SandboxResult
from sandbox.worker import KEYBOARD_INTERRUPT_CODE, SYSTEM_EXIT_CODE, run_worker

EXIT_WAIT_SECONDS = 1
EXIT_SIGNALS = {SYSTEM_EXIT_CODE: SystemExit, KEYBOARD_INTERRUPT_CODE: KeyboardInterrupt}


@dataclass
class WorkerReply:
    """What the worker has sent so far."""

    output: LimitedOutput
    final_answer: str | None = None


class Sandbox:
    """Runs untrusted code in a worker process that can be stopped."""

    def __init__(self, config: SandboxConfig) -> None:
        self._config = config
        self._start_worker()

    def run(self, code: str) -> SandboxResult:
        """Run the code, and explain in the output if the worker had to restart."""
        limit = self._config.max_execution_time_seconds
        reply = WorkerReply(LimitedOutput(self._config.max_output_characters))
        try:
            self._channel.send(Message(kind=MessageKind.CODE, text=code))
            if self._receive(reply, limit):
                return SandboxResult(
                    output=reply.output.getvalue(), final_answer=reply.final_answer
                )
            problem = f"TimeoutError: stopped after {limit} seconds."
        except (EOFError, ConnectionError, ValidationError):
            problem = "SandboxError: the process running the code stopped unexpectedly."
            self._process.join(timeout=EXIT_WAIT_SECONDS)
        self.close()
        exit_code = self._process.exitcode
        self._start_worker()
        if exit_code in EXIT_SIGNALS:
            raise EXIT_SIGNALS[exit_code]
        printed = _end_with_newline(reply.output.getvalue())
        return SandboxResult(
            output=f"{printed}{problem} All variables were lost.\n",
            final_answer=reply.final_answer,
        )

    def close(self) -> None:
        self._process.kill()
        self._process.join()
        self._channel.close()

    def _receive(self, reply: WorkerReply, limit: float) -> bool:
        """Fill the reply, and return whether the code finished before the time ran out."""
        deadline = time.monotonic() + limit
        while (remaining := deadline - time.monotonic()) > 0 and self._channel.wait(remaining):
            message = self._channel.receive()
            if message.kind is MessageKind.DONE:
                return True
            if message.kind is MessageKind.FINAL_ANSWER:
                reply.final_answer = message.text
            else:
                reply.output.write(message.text)
        return False

    def _start_worker(self) -> None:
        context = multiprocessing.get_context("spawn")
        connection, worker_connection = context.Pipe()
        self._channel = MessageChannel(connection)
        self._process = context.Process(
            target=run_worker, args=(worker_connection, self._config), daemon=True
        )
        self._process.start()
        worker_connection.close()


def _end_with_newline(text: str) -> str:
    """Return the text ready to be followed by a new line."""
    if not text or text.endswith("\n"):
        return text
    return text + "\n"
