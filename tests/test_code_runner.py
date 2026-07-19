import pytest

from sandbox.code_runner import CodeRunner
from sandbox.import_guard import ImportGuard


@pytest.fixture
def runner():
    return CodeRunner(ImportGuard(["random"]))


def test_variables_are_kept_between_runs(runner):
    runner.run("x = 5")

    assert runner.run("print(x)") == "5\n"


def test_output_before_an_error_is_kept(runner):
    assert runner.run("print('a')\n1 / 0") == "a\nZeroDivisionError: division by zero\n"


@pytest.mark.parametrize(
    ("code", "error"),
    [
        ("import os", "ImportError: Import of 'os' is not allowed"),
        ("import random\nrandom._os", "PermissionError: Access to '_os' is not allowed"),
        ("eval('1')", "NameError: name 'eval' is not defined"),
        ("print(", "SyntaxError: '(' was never closed"),
    ],
)
def test_refused_or_broken_code_returns_its_error(runner, code, error):
    assert runner.run(code).startswith(error)


@pytest.mark.parametrize("signal", [SystemExit, KeyboardInterrupt])
def test_exit_signals_are_not_hidden(runner, signal):
    with pytest.raises(signal):
        runner.run(f"raise {signal.__name__}")
