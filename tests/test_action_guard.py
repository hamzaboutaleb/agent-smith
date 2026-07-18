import pytest

from sandbox.action_guard import ActionGuard
from sandbox.path_guard import PathGuard


@pytest.fixture
def guard(tmp_path):
    return ActionGuard(PathGuard([str(tmp_path)]))


@pytest.mark.parametrize("event", ["os.system", "socket.__new__", "subprocess.Popen"])
def test_dangerous_action_is_refused(guard, event):
    with pytest.raises(PermissionError, match=event):
        guard.check(event, ())


def test_opening_a_file_in_an_allowed_directory_is_accepted(guard, tmp_path):
    guard.check("open", (f"{tmp_path}/a.txt", "r", 0))


@pytest.mark.parametrize("path", ["/etc/passwd", b"/etc/passwd"])
def test_opening_a_file_elsewhere_is_refused(guard, path):
    with pytest.raises(PermissionError, match="/etc/passwd"):
        guard.check("open", (path, "r", 0))
