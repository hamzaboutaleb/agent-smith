import subprocess
import sys

import pytest

LOCK = "import os, socket\nfrom sandbox.system_wall import lock_process\nlock_process()\n"


@pytest.mark.parametrize(
    "action",
    [
        "open('/etc/hostname')",
        "os.execv('/bin/true', ['true'])",
        "socket.create_connection(('127.0.0.1', 9))",
    ],
)
def test_locked_process_is_refused(action):
    result = subprocess.run([sys.executable, "-c", LOCK + action], capture_output=True, text=True)

    assert "PermissionError" in result.stderr
