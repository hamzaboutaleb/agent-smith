"""Hides the dangerous parts of authorized modules."""

from collections.abc import Callable
from types import ModuleType

# These turn a text into access to an attribute, so the code checker cannot see it.
HIDDEN_NAMES = {
    "operator": ("attrgetter", "methodcaller"),
    "string": ("Formatter",),
}


class ModuleViews:
    """Builds copies of modules without unauthorized modules and hidden names.

    Real modules give access to `sys`, and from there to every loaded module,
    including the sandbox's own rules.
    """

    def __init__(self, is_allowed: Callable[[str], bool]) -> None:
        self._is_allowed = is_allowed
        self._views: dict[str, ModuleType] = {}

    def get(self, module: ModuleType) -> ModuleType:
        name = module.__name__
        if name not in self._views:
            self._views[name] = ModuleType(name)
            self._fill(self._views[name], module)
        return self._views[name]

    def _fill(self, view: ModuleType, module: ModuleType) -> None:
        hidden = HIDDEN_NAMES.get(module.__name__, ())
        for name, value in vars(module).items():
            if name in hidden:
                continue
            if not isinstance(value, ModuleType):
                setattr(view, name, value)
            elif self._is_allowed(value.__name__):
                setattr(view, name, self.get(value))
