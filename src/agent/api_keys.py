"""Finds the API keys of an LLM service in the environment variables."""

import os
from urllib.parse import urlparse

GENERAL_VARIABLE = "LLM_API_KEY"


def read_api_keys(provider_url: str) -> list[str]:
    """Return the keys of the service, which are separated by commas."""
    value = os.environ.get(name_key_variable(provider_url)) or os.environ.get(GENERAL_VARIABLE, "")
    return [key.strip() for key in value.split(",") if key.strip()]


def name_key_variable(provider_url: str) -> str:
    """Return for example GROQ_API_KEY for https://api.groq.com/openai/v1."""
    host = urlparse(provider_url).hostname or ""
    service = host.split(".")[-2:][0]
    return f"{service.upper().replace('-', '_')}_API_KEY"
