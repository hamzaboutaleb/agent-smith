"""Built-in functions that sandboxed code may use."""

import builtins
from collections.abc import Callable

BLOCKED_BUILTINS = {
    "eval", "exec", "compile",
    "getattr", "setattr", "delattr",
    "globals", "locals", "vars",
    "input", "breakpoint", "help",
}


def build_safe_builtins(import_function: Callable) -> dict[str, object]:
    """Return Python's builtins without the dangerous ones."""
    safe = {
        name: value
        for name, value in vars(builtins).items()
        if not name.startswith("_") and name not in BLOCKED_BUILTINS
    }
    safe["__import__"] = import_function
    safe["__build_class__"] = builtins.__build_class__
    return safe
