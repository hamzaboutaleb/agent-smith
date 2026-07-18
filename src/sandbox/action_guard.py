"""Rules for the sensitive actions Python reports while code runs."""

import os

from sandbox.path_guard import PathGuard

BLOCKED_ACTIONS = ("os.", "shutil.", "socket.", "subprocess.", "ctypes.")


class ActionGuard:
    """Refuses dangerous actions, however the code reaches them."""

    def __init__(self, path_guard: PathGuard) -> None:
        self._path_guard = path_guard

    def check(self, event: str, args: tuple) -> None:
        if event.startswith(BLOCKED_ACTIONS):
            raise PermissionError(f"Action '{event}' is not allowed")
        if event == "open" and isinstance(args[0], (str, bytes)):
            self._require_allowed_path(os.fsdecode(args[0]))

    def _require_allowed_path(self, path: str) -> None:
        if not self._path_guard.is_allowed(path):
            raise PermissionError(f"Access to '{path}' is not allowed")
