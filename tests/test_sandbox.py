import multiprocessing

import pytest

from sandbox.config import DEFAULT_IMPORTS, SandboxConfig
from sandbox.sandbox import Sandbox

CRASH_THE_PROCESS = """
import sys
sys.setrecursionlimit(10**9)
def f(): f()
f()
"""

# If this message were opened as a Python object, it would call getpid() in our process.
SEND_A_TRAPPED_MESSAGE = r"""
import sys
process = sys.modules['multiprocessing.process'].current_process()
connection = sys.modules['operator'].attrgetter('_args')(process)[0]
connection.send_bytes(b'cposix\ngetpid\n(tR.')
"""


@pytest.fixture
def sandbox():
    # `sys` is allowed so that tests can check what happens if the outer wall falls.
    config = SandboxConfig(
        max_execution_time_seconds=1, authorized_imports=[*DEFAULT_IMPORTS, "sys"]
    )
    sandbox = Sandbox(config)
    yield sandbox
    sandbox.close()


def test_variables_are_kept_between_runs(sandbox):
    sandbox.run("x = 5")

    assert sandbox.run("print(x)").output == "5\n"


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("print('I am finished!')", None),
        ("final_answer('def f(): return 1')", "def f(): return 1"),
        ("final_answer(42)", "42"),
        ("final_answer('a')\nfinal_answer('b')", "b"),
    ],
)
def test_only_final_answer_gives_the_final_answer(sandbox, code, expected):
    assert sandbox.run(code).final_answer == expected


def test_final_answer_is_not_mixed_with_the_output(sandbox):
    result = sandbox.run("print('testing')\nfinal_answer('solution')")

    assert result.output == "testing\n"


def test_final_answer_is_forgotten_in_the_next_run(sandbox):
    sandbox.run("final_answer('a')")

    assert sandbox.run("print('b')").final_answer is None


def test_endless_code_is_stopped(sandbox):
    assert sandbox.run("while True: pass").output.startswith("TimeoutError: stopped after 1 seconds")


def test_output_before_a_timeout_is_kept(sandbox):
    output = sandbox.run("print('step 1')\nwhile True: pass").output

    assert output.startswith("step 1\nTimeoutError")


def test_timeout_message_starts_on_its_own_line(sandbox):
    output = sandbox.run("print('a', end='')\nwhile True: pass").output

    assert output.startswith("a\nTimeoutError")


def test_output_before_a_crash_is_kept(sandbox):
    output = sandbox.run("print('step 1')" + CRASH_THE_PROCESS).output

    assert output.startswith("step 1\nSandboxError")


def test_error_after_long_output_is_still_visible():
    sandbox = Sandbox(SandboxConfig(max_output_characters=100))

    output = sandbox.run("for i in range(1000): print(i)\n1 / 0").output
    sandbox.close()

    assert "characters removed" in output
    assert output.endswith("ZeroDivisionError: division by zero\n")


def test_sandbox_restarts_without_old_variables_after_a_timeout(sandbox):
    sandbox.run("x = 5")
    sandbox.run("while True: pass")

    assert sandbox.run("print(x)").output.startswith("NameError")
    assert sandbox.run("print('alive')").output == "alive\n"


def test_code_using_too_much_memory_is_refused(sandbox):
    assert sandbox.run("y = 'a' * 10**10").output.startswith("MemoryError")


def test_variables_are_kept_after_a_memory_error(sandbox):
    sandbox.run("x = 5")
    sandbox.run("y = 'a' * 10**10")

    assert sandbox.run("print(x)").output == "5\n"


def test_sandbox_survives_a_crash_of_the_worker(sandbox):
    assert sandbox.run(CRASH_THE_PROCESS).output.startswith("SandboxError")
    assert sandbox.run("print('alive')").output == "alive\n"


@pytest.mark.parametrize(
    ("code", "signal"),
    [
        ("raise SystemExit", SystemExit),
        ("exit()", SystemExit),
        ("raise KeyboardInterrupt", KeyboardInterrupt),
    ],
)
def test_exit_signal_reaches_us_and_the_sandbox_still_works(sandbox, code, signal):
    with pytest.raises(signal):
        sandbox.run(code)

    assert sandbox.run("print('alive')").output == "alive\n"


def test_linux_refuses_files_when_our_guard_is_switched_off(sandbox):
    sandbox.run("import sys\nsys.modules['sandbox.path_guard'].PathGuard.is_allowed = lambda *a: True")

    assert "[Errno 13]" in sandbox.run("open('/etc/hostname')").output


def test_trapped_message_is_refused(sandbox):
    assert sandbox.run(SEND_A_TRAPPED_MESSAGE).output.startswith("SandboxError")


def test_rules_cannot_be_reached_through_an_authorized_module():
    sandbox = Sandbox(SandboxConfig())

    output = sandbox.run("import re\nre.enum.sys.modules['sandbox.action_guard']").output
    sandbox.close()

    assert output == "AttributeError: module 're' has no attribute 'enum'\n"


def test_close_leaves_no_process_behind():
    sandbox = Sandbox(SandboxConfig())

    sandbox.close()

    assert multiprocessing.active_children() == []
