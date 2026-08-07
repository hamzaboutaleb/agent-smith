"""Entry point of the separate process that runs sandboxed code."""

import contextlib
import errno
import importlib
import os
import resource
import sys
from collections.abc import Iterable, Mapping
from multiprocessing.connection import Connection

from sandbox.action_guard import ActionGuard
from sandbox.code_runner import CodeRunner
from sandbox.config import SandboxConfig
from sandbox.import_guard import ImportGuard, add_hidden_helpers
from sandbox.message import Message, MessageKind
from sandbox.message_channel import MessageChannel
from sandbox.message_writer import MessageWriter
from sandbox.path_guard import PathGuard
from sandbox.system_wall import lock_process
from sandbox.tool_function import build_tool_function

SYSTEM_EXIT_CODE = 101
KEYBOARD_INTERRUPT_CODE = 102
NO_LANDLOCK = (errno.ENOSYS, errno.EOPNOTSUPP)  # too old, or switched off
NO_LANDLOCK_WARNING = (
    "Warning: this Linux has no Landlock, so only the Python guards protect your files."
)


def run_worker(
    connection: Connection, config: SandboxConfig, tools: Mapping[str, list[str]]
) -> None:
    """Receive code, run it, and send back its output, forever."""
    _limit_memory(config.max_memory_mb)
    os.environ.clear()
    authorized_imports = add_hidden_helpers(config.authorized_imports)
    _load_modules(authorized_imports)
    _lock_if_possible(config.allowed_directories)
    channel = MessageChannel(connection)
    output = MessageWriter(channel)

    def final_answer(answer: object) -> None:
        channel.send(Message(kind=MessageKind.FINAL_ANSWER, text=str(answer)))

    functions = {
        name: build_tool_function(name, parameters, channel)
        for name, parameters in tools.items()
    }
    functions["final_answer"] = final_answer  # ours wins over a tool with the same name
    runner = CodeRunner(ImportGuard(authorized_imports), functions)
    guard = ActionGuard(PathGuard(config.allowed_directories))
    sys.addaudithook(guard.check)
    try:
        while True:
            runner.run(channel.receive().text, output)
            channel.send(Message(kind=MessageKind.DONE))
    except SystemExit:
        sys.exit(SYSTEM_EXIT_CODE)
    except KeyboardInterrupt:
        sys.exit(KEYBOARD_INTERRUPT_CODE)


def _limit_memory(max_memory_mb: int) -> None:
    """Make the system refuse memory above the limit."""
    max_bytes = max_memory_mb * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (max_bytes, max_bytes))


def _lock_if_possible(allowed_directories: Iterable[str]) -> None:
    """Lock the process, or warn if this Linux cannot do it."""
    try:
        lock_process(allowed_directories)
    except OSError as error:
        if error.errno not in NO_LANDLOCK:
            raise
        print(NO_LANDLOCK_WARNING, file=sys.stderr)


def _load_modules(authorized_imports: Iterable[str]) -> None:
    """Import modules early, because the guard later refuses to read their files."""
    for entry in authorized_imports:
        with contextlib.suppress(ImportError):
            importlib.import_module(entry.removesuffix(".*"))
