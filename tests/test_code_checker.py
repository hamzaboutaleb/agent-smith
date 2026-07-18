import pytest

from sandbox.code_checker import check_code


@pytest.mark.parametrize("code", ["random._os", "random . _os"])
def test_private_attribute_is_refused(code):
    with pytest.raises(PermissionError, match="'_os' is not allowed"):
        check_code(code)


@pytest.mark.parametrize("code", ['print("random._os")', "random.randint(1, 6)"])
def test_harmless_code_is_accepted(code):
    check_code(code)
