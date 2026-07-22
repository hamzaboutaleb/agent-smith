"""Settings that define what sandboxed code is allowed to do."""

from pydantic import BaseModel, Field

DEFAULT_IMPORTS = (
    "math", "math.*",
    "collections", "collections.*",
    "itertools", "re", "json",
    "typing", "typing.*",
    "functools", "operator",
    "heapq", "bisect", "copy",
    "string", "random",
    "datetime", "datetime.*",
    "array", "cmath",
)
DEFAULT_DIRECTORIES = ("/testbed", "/tmp/agent")


class SandboxConfig(BaseModel):
    """Allowlist configuration: anything not listed here is blocked."""

    authorized_imports: list[str] = Field(default_factory=lambda: list(DEFAULT_IMPORTS))
    allowed_directories: list[str] = Field(default_factory=lambda: list(DEFAULT_DIRECTORIES))
    max_execution_time_seconds: int = Field(default=30, gt=0)
    max_memory_mb: int = Field(default=512, gt=0)
    max_output_characters: int = Field(default=10_000, ge=2)
