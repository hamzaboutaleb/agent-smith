"""Starts Docker containers and cleans them up."""

import subprocess
from collections.abc import Generator
from contextlib import contextmanager
from uuid import uuid4


@contextmanager
def running_container(image: str) -> Generator[str]:
    """Start a container, give its name, and remove it at the end, whatever happens."""
    name = f"agent-smith-{uuid4().hex}"
    try:
        _docker("run", "--detach", "--name", name, "--entrypoint", "sleep", image, "infinity")
        yield name
    finally:
        _docker("rm", "--force", "--volumes", name)


def _docker(*arguments: str) -> None:
    result = subprocess.run(["docker", *arguments], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Docker failed: {result.stderr.strip()}")
