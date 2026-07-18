"""File access rules for sandboxed code."""

from collections.abc import Iterable
from pathlib import Path


class PathGuard:
    """Decides which files sandboxed code may use."""

    def __init__(self, allowed_directories: Iterable[str]) -> None:
        self._directories = [Path(directory).resolve() for directory in allowed_directories]

    def is_allowed(self, path: str) -> bool:
        real_path = Path(path).resolve()
        return any(real_path.is_relative_to(directory) for directory in self._directories)
