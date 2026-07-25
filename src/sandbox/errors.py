"""Errors shared by the sandbox and its worker process."""


class ToolError(Exception):
    """A tool could not do what was asked."""
