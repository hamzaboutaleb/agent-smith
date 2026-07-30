"""Finds the code in the text written by the LLM."""

import re

PYTHON_BLOCK = re.compile(r"^```(?:python|py)[ \t]*\n(.*?)^```", re.DOTALL | re.MULTILINE)


def extract_code(reply: str) -> str | None:
    """Return the first Python block of the reply, or None if there is none."""
    block = PYTHON_BLOCK.search(reply)
    return block.group(1) if block else None
