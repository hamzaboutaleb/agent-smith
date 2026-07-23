import io

import pytest

from sandbox.code_runner import CodeRunner
from sandbox.import_guard import ImportGuard


@pytest.fixture
def run():
    runner = CodeRunner(ImportGuard(["random"]), {"double": lambda number: number * 2})

    def run_and_read_output(code):
        output = io.StringIO()
        runner.run(code, output)
        return output.getvalue()

    return run_and_read_output


def test_variables_are_kept_between_runs(run):
    run("x = 5")

    assert run("print(x)") == "5\n"


def test_given_functions_can_be_called(run):
    assert run("print(double(4))") == "8\n"


def test_overwritten_function_is_back_in_the_next_run(run):
    run("double = 'oops'")

    assert run("print(double(4))") == "8\n"


def test_output_before_an_error_is_kept(run):
    assert run("print('a')\n1 / 0") == "a\nZeroDivisionError: division by zero\n"


@pytest.mark.parametrize(
    ("code", "error"),
    [
        ("import os", "ImportError: Import of 'os' is not allowed"),
        ("import random\nrandom._os", "PermissionError: Access to '_os' is not allowed"),
        ("eval('1')", "NameError: name 'eval' is not defined"),
        ("print(", "SyntaxError: '(' was never closed"),
    ],
)
def test_refused_or_broken_code_returns_its_error(run, code, error):
    assert run(code).startswith(error)


@pytest.mark.parametrize("signal", [SystemExit, KeyboardInterrupt])
def test_exit_signals_are_not_hidden(run, signal):
    with pytest.raises(signal):
        run(f"raise {signal.__name__}")
