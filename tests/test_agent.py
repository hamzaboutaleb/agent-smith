import pytest
from openai import OpenAIError

from agent.agent import EXIT_CALLED, NO_CODE, NO_OUTPUT, Agent
from agent.llm import ChatMessage, LLMReply
from sandbox.config import SandboxConfig
from sandbox.sandbox import Sandbox

RULES = "Answer with code."
CALCULATE = "I will calculate it.\n```python\nprint(17 * 23)\n```"
ANSWER = "Now I know it.\n```python\nfinal_answer('391')\n```"


class FakeLLM:
    """Gives prepared replies, and remembers the first and the newest messages."""

    def __init__(self, replies):
        self._replies = iter(replies)
        self.received = []

    def complete(self, messages):
        self.first_message = messages[0]
        self.received.append(messages[-1].content)
        return LLMReply(text=next(self._replies), input_tokens=10, output_tokens=5)


@pytest.fixture
def sandbox():
    sandbox = Sandbox(SandboxConfig())
    yield sandbox
    sandbox.close()


def test_llm_sees_the_result_of_its_code_and_then_answers(sandbox):
    llm = FakeLLM([CALCULATE, ANSWER])

    result = Agent(llm, sandbox, RULES).solve("What is 17 * 23?", max_steps=5)

    assert result.final_answer == "391"
    assert llm.received == ["What is 17 * 23?", "Observation: 391\n"]


def test_every_step_is_written_down(sandbox):
    llm = FakeLLM([CALCULATE, ANSWER])

    first, second = Agent(llm, sandbox, RULES).solve("What is 17 * 23?", max_steps=5).steps

    assert (first.step, second.step) == (1, 2)
    assert (first.input_tokens, first.output_tokens) == (10, 5)
    assert first.llm_output == CALCULATE
    assert first.sandbox_input == "print(17 * 23)\n"
    assert first.sandbox_output == "391\n"


def test_conversation_starts_with_the_rules(sandbox):
    llm = FakeLLM([ANSWER])

    Agent(llm, sandbox, RULES).solve("What is 17 * 23?", max_steps=1)

    assert llm.first_message == ChatMessage(role="system", content=RULES)


def test_llm_is_told_when_it_sent_no_code(sandbox):
    llm = FakeLLM(["The answer is 391.", ANSWER])

    result = Agent(llm, sandbox, RULES).solve("What is 17 * 23?", max_steps=5)

    assert result.final_answer == "391"
    assert llm.received[-1] == f"Observation: {NO_CODE}"


def test_llm_is_told_when_its_code_printed_nothing(sandbox):
    llm = FakeLLM(["```python\nx = 5\n```", ANSWER])

    Agent(llm, sandbox, RULES).solve("What is 17 * 23?", max_steps=5)

    assert llm.received[-1] == f"Observation: {NO_OUTPUT}"


def test_exit_does_not_stop_the_agent(sandbox):
    llm = FakeLLM(["```python\nexit()\n```", ANSWER])

    result = Agent(llm, sandbox, RULES).solve("What is 17 * 23?", max_steps=5)

    assert result.final_answer == "391"
    assert llm.received[-1] == f"Observation: {EXIT_CALLED}"


def test_agent_gives_up_after_the_last_step(sandbox):
    llm = FakeLLM([CALCULATE] * 3)

    result = Agent(llm, sandbox, RULES).solve("What is 17 * 23?", max_steps=3)

    assert result.final_answer is None
    assert len(llm.received) == 3


def test_llm_can_correct_a_refused_answer(sandbox):
    llm = FakeLLM(["```python\nfinal_answer('many')\n```", ANSWER])

    def check_answer(answer):
        return None if answer.isdigit() else "Answer with a number."

    result = Agent(llm, sandbox, RULES, check_answer).solve("What is 17 * 23?", max_steps=5)

    assert result.final_answer == "391"
    assert llm.received[-1] == "Observation: Answer with a number."


def test_steps_are_kept_when_the_llm_fails(sandbox):
    class FailingLLM(FakeLLM):
        def complete(self, messages):
            if self.received:
                raise OpenAIError("no more requests today")
            return super().complete(messages)

    result = Agent(FailingLLM([CALCULATE]), sandbox, RULES).solve("What is 17 * 23?", max_steps=5)

    assert (result.final_answer, result.error) == (None, "no more requests today")
    assert [step.sandbox_output for step in result.steps] == ["391\n"]
