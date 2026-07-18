import pytest

from sandbox.safe_builtins import build_safe_builtins


def refuse_import(*args):
    raise ImportError("refused by the test")


def run_with_safe_builtins(code):
    namespace = {"__builtins__": build_safe_builtins(refuse_import), "__name__": "__main__"}
    exec(code, namespace)
    return namespace


def test_harmless_builtins_work():
    assert run_with_safe_builtins("result = len([1, 2])")["result"] == 2


def test_classes_can_be_created():
    assert run_with_safe_builtins("class Box:\n    size = 3\nresult = Box.size")["result"] == 3


@pytest.mark.parametrize("name", ["eval", "getattr", "__loader__"])
def test_dangerous_builtins_do_not_exist(name):
    with pytest.raises(NameError, match=name):
        run_with_safe_builtins(name)


def test_imports_use_the_given_function():
    with pytest.raises(ImportError, match="refused by the test"):
        run_with_safe_builtins("import math")
