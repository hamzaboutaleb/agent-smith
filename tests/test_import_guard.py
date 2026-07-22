import pytest

from sandbox.import_guard import ImportGuard, add_hidden_helpers


@pytest.mark.parametrize(
    ("authorized", "module_name", "expected"),
    [
        ("math", "math", True),
        ("math", "os", False),
        ("math", "mathematics", False),
        ("collections", "collections.abc", False),
        ("collections.*", "collections.abc", True),
        ("collections.*", "collections_evil", False),
    ],
)
def test_is_allowed(authorized, module_name, expected):
    guard = ImportGuard([authorized])

    assert guard.is_allowed(module_name) is expected


def test_hidden_helpers_are_added_only_for_the_module_that_needs_them():
    assert add_hidden_helpers(["math"]) == ["math"]
    assert add_hidden_helpers(["datetime"]) == ["datetime", "_strptime", "time"]


def run_with_guard(code, authorized):
    guard = ImportGuard(authorized)
    namespace = {"__builtins__": {"__import__": guard.import_module}}
    exec(code, namespace)
    return namespace


def test_authorized_import_works():
    namespace = run_with_guard("import math\nresult = math.sqrt(16)", ["math"])

    assert namespace["result"] == 4.0


def test_unauthorized_import_is_refused():
    with pytest.raises(ImportError, match="'os' is not allowed"):
        run_with_guard("import os", ["math"])


def test_function_can_be_imported_from_authorized_module():
    namespace = run_with_guard("from random import randint", ["random"])

    assert callable(namespace["randint"])


def test_module_hidden_inside_authorized_module_is_refused():
    with pytest.raises(ImportError, match="'os' is not allowed"):
        run_with_guard("from random import _os", ["random"])
