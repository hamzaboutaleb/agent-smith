"""Runs code inside the current process with restricted builtins."""

import contextlib
from collections.abc import Callable, Mapping
from typing import TextIO

from sandbox.code_checker import check_code
from sandbox.import_guard import ImportGuard
from sandbox.safe_builtins import build_safe_builtins


class CodeRunner:
    """Runs code with restricted builtins and keeps its variables."""

    def __init__(self, import_guard: ImportGuard, functions: Mapping[str, Callable]) -> None:
        self._functions = functions
        self._namespace = {
            "__name__": "__main__",
            "__builtins__": build_safe_builtins(import_guard.import_module),
        }

    def run(self, code: str, output: TextIO) -> None:
        """Write what the code prints to `output`, including its error if it fails."""
        self._namespace.update(self._functions)  # the code may have overwritten them
        with contextlib.redirect_stdout(output):
            try:
                check_code(code)
                exec(code, self._namespace)
            except Exception as error:
                print(f"{type(error).__name__}: {error}")
