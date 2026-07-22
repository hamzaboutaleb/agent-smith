"""Keeps sandbox output short enough for the LLM to read."""

import io


class LimitedOutput(io.TextIOBase):
    """A text stream that keeps the start and the end, and removes the middle."""

    def __init__(self, max_characters: int) -> None:
        self._half = max_characters // 2
        self._start = ""
        self._end = ""
        self._removed = 0

    def write(self, text: str) -> int:
        room = self._half - len(self._start)
        self._start += text[:room]
        self._end += text[room:]
        self._removed += max(0, len(self._end) - self._half)
        self._end = self._end[-self._half:]
        return len(text)

    def getvalue(self) -> str:
        if not self._removed:
            return self._start + self._end
        return f"{self._start}\n[... {self._removed} characters removed ...]\n{self._end}"
