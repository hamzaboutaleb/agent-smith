import pytest

from sandbox.import_guard import ImportGuard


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
