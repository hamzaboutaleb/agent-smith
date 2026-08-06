import operator
from types import ModuleType

from sandbox.module_view import ModuleViews


def make_module(name, **content):
    module = ModuleType(name)
    vars(module).update(content)
    return module


def test_only_unauthorized_inner_modules_are_hidden():
    module = make_module("outer", number=1, safe=make_module("safe"), secret=make_module("secret"))

    view = ModuleViews(lambda name: name == "safe").get(module)

    assert view.number == 1
    assert view.safe.__name__ == "safe"
    assert not hasattr(view, "secret")
    assert hasattr(module, "secret")


def test_modules_that_contain_each_other_are_supported():
    first, second = make_module("first"), make_module("second")
    first.second, second.first = second, first

    view = ModuleViews(lambda name: True).get(first)

    assert view.second.first is view


def test_functions_that_read_attributes_by_name_are_hidden():
    view = ModuleViews(lambda name: True).get(operator)

    assert not hasattr(view, "attrgetter")
    assert view.itemgetter(1)("ab") == "b"
