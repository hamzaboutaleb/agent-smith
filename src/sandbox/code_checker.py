"""Checks sandboxed code before it runs."""

import ast


def check_code(code: str) -> None:
    """Refuse code that reads private attributes."""
    for node in ast.walk(ast.parse(code)):
        if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            raise PermissionError(f"Access to '{node.attr}' is not allowed")
