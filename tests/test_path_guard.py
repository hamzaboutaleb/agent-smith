import pytest

from sandbox.path_guard import PathGuard


@pytest.fixture
def workspace(tmp_path):
    directory = tmp_path / "agent"
    directory.mkdir()
    return directory


@pytest.fixture
def guard(workspace):
    return PathGuard([str(workspace)])


def test_file_inside_allowed_directory_is_allowed(guard, workspace):
    assert guard.is_allowed(f"{workspace}/a.txt")


def test_going_up_out_of_the_directory_is_refused(guard, workspace):
    assert not guard.is_allowed(f"{workspace}/../secret.txt")


def test_link_to_an_outside_file_is_refused(guard, workspace):
    link = workspace / "link"
    link.symlink_to("/etc/passwd")

    assert not guard.is_allowed(str(link))


def test_directory_with_a_similar_name_is_refused(guard, workspace):
    assert not guard.is_allowed(f"{workspace}-evil/a.txt")
