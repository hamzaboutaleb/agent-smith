"""Runs code inside the current process with restricted builtins."""

import contextlib
import io

from sandbox.code_checker import check_code
from sandbox.import_guard import ImportGuard
from sandbox.safe_builtins import build_safe_builtins


class CodeRunner:
    """Runs code with restricted builtins and keeps its variables."""

    def __init__(self, import_guard: ImportGuard) -> None:
        self._namespace = {
            "__name__": "__main__",
            "__builtins__": build_safe_builtins(import_guard.import_module),
        }

    def run(self, code: str) -> str:
        """Return what the code printed, including its error if it failed."""
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            try:
                check_code(code)
                exec(code, self._namespace)
            except Exception as error:
                print(f"{type(error).__name__}: {error}")
        return output.getvalue()
