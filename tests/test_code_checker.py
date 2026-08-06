import pytest

from sandbox.code_checker import check_code


@pytest.mark.parametrize("code", ["random._os", "random . _os"])
def test_private_attribute_is_refused(code):
    with pytest.raises(PermissionError, match="'_os' is not allowed"):
        check_code(code)


@pytest.mark.parametrize("name", ["gi_frame", "f_back", "tb_frame", "co_consts"])
def test_internal_attribute_is_refused(name):
    with pytest.raises(PermissionError, match=f"'{name}' is not allowed"):
        check_code(f"x.{name}")


@pytest.mark.parametrize("code", ['print("random._os")', "random.randint(1, 6)"])
def test_harmless_code_is_accepted(code):
    check_code(code)
