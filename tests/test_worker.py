import multiprocessing

import pytest

from sandbox.config import DEFAULT_IMPORTS, SandboxConfig
from sandbox.message import Message, MessageKind
from sandbox.message_channel import MessageChannel
from sandbox.worker import run_worker

# The tests allow `sys` to check that the inner walls hold if the outer one falls.
REACH_MODULES = "import sys\nmodules = sys.modules\n"


@pytest.fixture
def run_in_worker(tmp_path, monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "do-not-leak")
    context = multiprocessing.get_context("spawn")
    connection, worker_connection = context.Pipe()
    config = SandboxConfig(
        allowed_directories=[str(tmp_path)],
        authorized_imports=[*DEFAULT_IMPORTS, "sys"],
    )
    process = context.Process(target=run_worker, args=(worker_connection, config, {}))
    process.start()
    channel = MessageChannel(connection)

    def run(code):
        channel.send(Message(kind=MessageKind.CODE, text=code))
        output = ""
        while True:
            assert channel.wait(seconds=10), "the worker did not answer"
            message = channel.receive()
            if message.kind is MessageKind.DONE:
                return output
            output += message.text

    yield run
    process.kill()
    process.join()


def test_variables_are_kept_between_runs(run_in_worker):
    run_in_worker("x = 5")

    assert run_in_worker("print(x)") == "5\n"


def test_files_in_an_allowed_directory_can_be_used(run_in_worker, tmp_path):
    path = f"{tmp_path}/a.txt"
    run_in_worker(f"with open('{path}', 'w') as file:\n    file.write('hi')")

    assert run_in_worker(f"print(open('{path}').read())") == "hi\n"


@pytest.mark.parametrize(
    ("code", "error"),
    [
        ("open('/etc/passwd')", "Access to '/etc/passwd' is not allowed"),
        (REACH_MODULES + "modules['os'].system('ls')", "Action 'os.system' is not allowed"),
        (REACH_MODULES + "modules['socket'].socket()", "Action 'socket.__new__' is not allowed"),
    ],
)
def test_dangerous_action_is_refused(run_in_worker, code, error):
    assert run_in_worker(code) == f"PermissionError: {error}\n"


@pytest.mark.parametrize(
    ("code", "result"),
    [
        ("datetime.strptime('2024-01-02', '%Y-%m-%d').day", "2"),
        ("datetime(2024, 1, 2).strftime('%d/%m')", "02/01"),
    ],
)
def test_dates_can_be_read_and_written(run_in_worker, code, result):
    assert run_in_worker(f"from datetime import datetime\nprint({code})") == f"{result}\n"


def test_environment_variables_are_hidden(run_in_worker):
    assert run_in_worker(REACH_MODULES + "print(dict(modules['os'].environ))") == "{}\n"
