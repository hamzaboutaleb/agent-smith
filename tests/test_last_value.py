import pytest

from agent.last_value import show_last_value


@pytest.mark.parametrize(
    ("code", "output"),
    [
        ("x = 'a\\nb'\nx", "a\nb\n"),
        ("x = 1", ""),
        ("print(1)", "1\n"),
        ("[].append(1)", ""),
    ],
)
def test_value_of_the_last_line_is_printed_once(code, output, capsys):
    exec(show_last_value(code), {})

    assert capsys.readouterr().out == output


def test_broken_code_is_not_changed():
    assert show_last_value("print(") == "print("
