import pytest

from sandbox.limited_output import LimitedOutput

SHORTENED = "01234\n[... 3 characters removed ...]\n89ABC"


@pytest.mark.parametrize(
    ("written", "expected"),
    [
        ([], ""),
        (["0123456789"], "0123456789"),
        (["0123456789ABC"], SHORTENED),
        (list("0123456789ABC"), SHORTENED),
    ],
)
def test_only_the_middle_of_long_output_is_removed(written, expected):
    output = LimitedOutput(max_characters=10)

    for text in written:
        output.write(text)

    assert output.getvalue() == expected
