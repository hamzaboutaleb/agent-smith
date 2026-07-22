"""Import rules for sandboxed code."""

import builtins
from collections.abc import Iterable
from types import ModuleType

from sandbox.module_view import ModuleViews

HIDDEN_HELPERS = {"datetime": ("_strptime", "time")}


def add_hidden_helpers(authorized_imports: Iterable[str]) -> list[str]:
    """Also authorize the modules that Python itself needs behind the scenes."""
    entries = list(authorized_imports)
    helpers = [helper for entry in entries for helper in HIDDEN_HELPERS.get(entry, ())]
    return entries + helpers


class ImportGuard:
    """Decides which modules sandboxed code may import."""

    def __init__(self, authorized_imports: Iterable[str]) -> None:
        entries = set(authorized_imports)
        self._modules = {entry for entry in entries if not entry.endswith(".*")}
        self._submodule_prefixes = tuple(entry[:-1] for entry in entries - self._modules)
        self._views = ModuleViews(self.is_allowed)

    def is_allowed(self, module_name: str) -> bool:
        return module_name in self._modules or module_name.startswith(self._submodule_prefixes)

    def import_module(self, name, globals=None, locals=None, fromlist=(), level=0):
        """Replace `__import__`, refusing modules that are not authorized."""
        self._require_allowed(name)
        module = builtins.__import__(name, globals, locals, fromlist, level)
        for item in fromlist or ():
            value = getattr(module, item, None)
            if isinstance(value, ModuleType):
                self._require_allowed(value.__name__)
        return self._views.get(module)

    def _require_allowed(self, module_name: str) -> None:
        if not self.is_allowed(module_name):
            raise ImportError(f"Import of '{module_name}' is not allowed")
