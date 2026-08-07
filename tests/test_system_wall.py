import subprocess
import sys

import pytest

LOCK = """
import os, socket, sys
from sandbox.system_wall import lock_process
lock_process([sys.argv[1], "/does/not/exist"])
"""


def run_locked(code, directory):
    command = [sys.executable, "-c", LOCK + code, str(directory)]
    return subprocess.run(command, capture_output=True, text=True)


@pytest.mark.parametrize(
    "action",
    [
        "open('/etc/hostname')",
        "os.execv('/bin/true', ['true'])",
        "socket.create_connection(('127.0.0.1', 9))",
    ],
)
def test_locked_process_is_refused(action, tmp_path):
    assert "PermissionError" in run_locked(action, tmp_path).stderr


def test_allowed_directory_stays_open(tmp_path):
    run_locked("open(sys.argv[1] + '/note', 'w').write('hello')", tmp_path)

    assert (tmp_path / "note").read_text() == "hello"
