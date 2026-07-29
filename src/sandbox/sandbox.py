"""The sandbox used by the rest of the project."""

import multiprocessing
import time
from dataclasses import dataclass

from pydantic import ValidationError

from sandbox.config import SandboxConfig
from sandbox.errors import ToolError
from sandbox.limited_output import LimitedOutput
from sandbox.message import Message, MessageKind, ToolCall
from sandbox.message_channel import MessageChannel
from sandbox.result import SandboxResult
from sandbox.tool_client import ToolClient
from sandbox.worker import KEYBOARD_INTERRUPT_CODE, SYSTEM_EXIT_CODE, run_worker

EXIT_WAIT_SECONDS = 1
READ_RESOURCE = "read_resource"
GET_PROMPT = "get_prompt"
SERVER_FUNCTIONS = {READ_RESOURCE: ["uri"], GET_PROMPT: ["name", "arguments"]}
EXIT_SIGNALS = {SYSTEM_EXIT_CODE: SystemExit, KEYBOARD_INTERRUPT_CODE: KeyboardInterrupt}


@dataclass
class WorkerReply:
    """What the worker has sent so far."""

    output: LimitedOutput
    final_answer: str | None = None


class Sandbox:
    """Runs untrusted code in a worker process that can be stopped."""

    def __init__(self, config: SandboxConfig, tool_client: ToolClient | None = None) -> None:
        self._config = config
        self._tool_client = tool_client
        self._tools = _read_tool_parameters(tool_client) if tool_client else {}
        self._start_worker()

    def run(self, code: str) -> SandboxResult:
        """Run the code, and explain in the output if the worker had to restart."""
        reply = WorkerReply(LimitedOutput(self._config.max_output_characters))
        problem = self._execute(code, reply)
        output = reply.output.getvalue()
        if problem:
            self._restart()
            output = f"{_end_with_newline(output)}{problem} All variables were lost.\n"
        return SandboxResult(output=output, final_answer=reply.final_answer)

    def close(self) -> None:
        self._process.kill()
        self._process.join()
        self._channel.close()

    def _execute(self, code: str, reply: WorkerReply) -> str | None:
        """Fill the reply, and return what went wrong, if anything."""
        limit = self._config.max_execution_time_seconds
        try:
            self._channel.send(Message(kind=MessageKind.CODE, text=code))
            if self._receive(reply, limit):
                return None
            return f"TimeoutError: stopped after {limit} seconds."
        except (EOFError, ConnectionError, ValidationError):
            self._process.join(timeout=EXIT_WAIT_SECONDS)
            return "SandboxError: the process running the code stopped unexpectedly."

    def _receive(self, reply: WorkerReply, limit: float) -> bool:
        """Fill the reply, and return whether the code finished before the time ran out."""
        deadline = time.monotonic() + limit
        while (remaining := deadline - time.monotonic()) > 0 and self._channel.wait(remaining):
            message = self._channel.receive()
            if message.kind is MessageKind.DONE:
                return True
            if message.kind is MessageKind.TOOL_CALL:
                started = time.monotonic()
                self._channel.send(self._answer_tool_call(message.text))
                deadline += time.monotonic() - started  # tools do not use the code's time
            elif message.kind is MessageKind.FINAL_ANSWER:
                reply.final_answer = message.text
            else:
                reply.output.write(message.text)
        return False

    def _answer_tool_call(self, request: str) -> Message:
        """Run the requested tool, and return its result or its error as a message."""
        call = ToolCall.model_validate_json(request)
        try:
            return Message(kind=MessageKind.TOOL_RESULT, text=self._use_server(call))
        except ToolError as error:
            return Message(kind=MessageKind.TOOL_ERROR, text=str(error))

    def _use_server(self, call: ToolCall) -> str:
        if call.name in self._tools:
            return self._tool_client.call_tool(call.name, call.arguments)
        if call.name == READ_RESOURCE and self._tool_client:
            return self._tool_client.read_resource(str(call.arguments.get("uri", "")))
        if call.name == GET_PROMPT and self._tool_client:
            return self._get_prompt(call.arguments)
        raise ToolError(f"Unknown tool: {call.name}")

    def _get_prompt(self, request: dict[str, object]) -> str:
        values = request.get("arguments", {})
        if not isinstance(values, dict):
            raise ToolError("The arguments of a prompt must be a dictionary")
        texts = {name: str(value) for name, value in values.items()}
        return self._tool_client.get_prompt(str(request.get("name", "")), texts)

    def _restart(self) -> None:
        """Replace the worker, and raise its exit signal if it left one."""
        self.close()
        exit_code = self._process.exitcode
        self._start_worker()
        if exit_code in EXIT_SIGNALS:
            raise EXIT_SIGNALS[exit_code]

    def _start_worker(self) -> None:
        functions = {**SERVER_FUNCTIONS, **self._tools} if self._tool_client else {}
        context = multiprocessing.get_context("spawn")
        connection, worker_connection = context.Pipe()
        self._channel = MessageChannel(connection)
        self._process = context.Process(
            target=run_worker, args=(worker_connection, self._config, functions), daemon=True
        )
        self._process.start()
        worker_connection.close()


def _read_tool_parameters(tool_client: ToolClient) -> dict[str, list[str]]:
    """Return the parameter names of each tool, by tool name."""
    return {
        tool.name: list(tool.inputSchema.get("properties", {}))
        for tool in tool_client.list_tools()
    }


def _end_with_newline(text: str) -> str:
    """Return the text ready to be followed by a new line."""
    if not text or text.endswith("\n"):
        return text
    return text + "\n"
