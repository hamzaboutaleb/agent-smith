"""Checks sandboxed code before it runs."""

import ast

# Private names, and the names that lead to frames and compiled code.
FORBIDDEN_STARTS = ("_", "f_", "gi_", "cr_", "ag_", "tb_", "co_")


def check_code(code: str) -> None:
    """Refuse code that reads private or internal attributes."""
    for node in ast.walk(ast.parse(code)):
        if isinstance(node, ast.Attribute) and node.attr.startswith(FORBIDDEN_STARTS):
            raise PermissionError(f"Access to '{node.attr}' is not allowed")
