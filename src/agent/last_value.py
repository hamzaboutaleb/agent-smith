"""Shows the LLM the value of its last line."""

import ast

PRINT_VALUE = "(lambda value: None if value is None else print(value))"


def show_last_value(code: str) -> str:
    """Make the code print the value of its last line, like a Python prompt does."""
    try:
        return _print_last_value(code)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return code  # the sandbox explains what is wrong


def _print_last_value(code: str) -> str:
    tree = ast.parse(code)
    if not tree.body or not isinstance(tree.body[-1], ast.Expr):
        return code
    last = tree.body[-1]
    print_value = ast.parse(PRINT_VALUE, mode="eval").body
    last.value = ast.Call(func=print_value, args=[last.value], keywords=[])
    return ast.unparse(tree)
