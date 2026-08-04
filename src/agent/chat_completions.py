"""Connection to any LLM service that speaks the same language as OpenAI."""

from openai import OpenAI

from agent.llm import ChatMessage, LLMReply

STOP_WORDS = ["Observation:"]  # the LLM must wait for the real result, not invent it


class ChatCompletionsLLM:
    """Sends the conversation to an LLM service, and returns its reply."""

    def __init__(self, client: OpenAI, model: str) -> None:
        self._client = client.with_options(max_retries=0)  # hidden retries would not be counted
        self._model = model

    def complete(self, messages: list[ChatMessage]) -> LLMReply:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[message.model_dump() for message in messages],
            stop=STOP_WORDS,
        )
        return LLMReply(
            text=response.choices[0].message.content or "",
            input_tokens=response.usage.prompt_tokens,
            output_tokens=response.usage.completion_tokens,
            model_name=self._model,
            api_url=str(self._client.base_url).rstrip("/"),
        )
