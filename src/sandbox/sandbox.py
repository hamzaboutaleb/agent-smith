"""The sandbox used by the rest of the project."""

import multiprocessing

from sandbox.config import SandboxConfig
from sandbox.worker import run_worker


class Sandbox:
    """Runs untrusted code in a worker process that can be stopped."""

    def __init__(self, config: SandboxConfig) -> None:
        self._config = config
        self._start_worker()

    def run(self, code: str) -> str:
        """Return the code's output, or explain why the worker had to restart."""
        limit = self._config.max_execution_time_seconds
        try:
            self._connection.send(code)
            if self._connection.poll(limit):
                return self._connection.recv()
            problem = f"TimeoutError: stopped after {limit} seconds."
        except (EOFError, ConnectionError):
            problem = "SandboxError: the process running the code stopped unexpectedly."
        self.close()
        self._start_worker()
        return f"{problem} All variables were lost.\n"

    def close(self) -> None:
        self._process.kill()
        self._process.join()
        self._connection.close()

    def _start_worker(self) -> None:
        context = multiprocessing.get_context("spawn")
        self._connection, worker_connection = context.Pipe()
        self._process = context.Process(
            target=run_worker, args=(worker_connection, self._config), daemon=True
        )
        self._process.start()
        worker_connection.close()
