"""Hides the modules that authorized modules contain."""

from collections.abc import Callable
from types import ModuleType


class ModuleViews:
    """Builds copies of modules without the unauthorized modules inside them.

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
        for name, value in vars(module).items():
            if not isinstance(value, ModuleType):
                setattr(view, name, value)
            elif self._is_allowed(value.__name__):
                setattr(view, name, self.get(value))
