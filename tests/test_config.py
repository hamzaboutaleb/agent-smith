import pytest
from pydantic import ValidationError

from sandbox.config import SandboxConfig


def test_dangerous_modules_are_not_allowed_by_default():
    config = SandboxConfig()

    assert "math" in config.authorized_imports
    assert "os" not in config.authorized_imports


def test_json_overrides_only_the_given_settings():
    config = SandboxConfig.model_validate_json('{"max_memory_mb": 256}')

    assert config.max_memory_mb == 256
    assert config.max_execution_time_seconds == 30


@pytest.mark.parametrize("field", ["max_execution_time_seconds", "max_memory_mb"])
def test_limits_must_be_positive(field):
    with pytest.raises(ValidationError):
        SandboxConfig(**{field: 0})
