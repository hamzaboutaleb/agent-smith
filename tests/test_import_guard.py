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
