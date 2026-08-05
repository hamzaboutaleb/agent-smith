import pytest

from agent.api_keys import name_key_variable, read_api_keys


@pytest.mark.parametrize(
    ("url", "variable"),
    [
        ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
        ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
        ("http://localhost:11434/v1", "LOCALHOST_API_KEY"),
    ],
)
def test_service_name_comes_from_the_address(url, variable):
    assert name_key_variable(url) == variable


def test_own_keys_are_used_before_the_general_key(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "first, second,")
    monkeypatch.setenv("LLM_API_KEY", "general")
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)

    assert read_api_keys("https://api.groq.com/openai/v1") == ["first", "second"]
    assert read_api_keys("https://api.mistral.ai/v1") == ["general"]
