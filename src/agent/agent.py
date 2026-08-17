"""The loop between the LLM and the sandbox."""

import logging
import time
from collections.abc import Callable

from openai import OpenAIError
from pydantic import BaseModel

from agent.code_extractor import extract_code
from agent.last_value import show_last_value
from agent.llm import LLM, ChatMessage, LLMReply
from agent.solution import StepMetrics
from sandbox.result import SandboxResult
from sandbox.sandbox import Sandbox

logger = logging.getLogger(__name__)

NO_CODE = (
    "No code was found in your reply. Write it between ```python and ```.\n"
    "If the task is done, call final_answer() in such a code block."
)
NO_OUTPUT = "Your code ran without errors, but it printed nothing. Use print() to see a value."
EXIT_CALLED = "Your code called exit(). All variables were lost. Call final_answer() to finish."

AnswerCheck = Callable[[str], str | None]
"""Returns what is wrong with a final answer, or None if it is accepted."""


class AgentResult(BaseModel):
    """The answer of the agent, and the steps that led to it."""

    final_answer: str | None
    steps: list[StepMetrics]
    error: str | None = None


class Agent:
    """Solves a task by letting an LLM write code and see its result."""

    def __init__(
        self,
        llm: LLM,
        sandbox: Sandbox,
        system_prompt: str,
        check_answer: AnswerCheck = lambda answer: None,
    ) -> None:
        self._llm = llm
        self._sandbox = sandbox
        self._system_prompt = system_prompt
        self._check_answer = check_answer

    def solve(self, task: str, max_steps: int) -> AgentResult:
        """Work until there is a final answer, the last step, or no reply from the LLM."""
        steps = []
        messages = [
            ChatMessage(role="system", content=self._system_prompt),
            ChatMessage(role="user", content=task),
        ]
        for number in range(1, max_steps + 1):
            logger.debug("Step %d: asking the LLM", number)
            started = time.perf_counter()
            try:
                reply = self._llm.complete(messages)
            except OpenAIError as error:
                return AgentResult(final_answer=None, steps=steps, error=str(error))
            request_time = time.perf_counter() - started
            code = extract_code(reply.text)
            result = self._run(code)
            steps.append(_describe_step(number, reply, request_time, code, result))
            _log_step(steps[-1])
            if result.final_answer is not None:
                return AgentResult(final_answer=result.final_answer, steps=steps)
            messages.append(ChatMessage(role="assistant", content=reply.text))
            observation = f"Observation: {result.output or NO_OUTPUT}"
            messages.append(ChatMessage(role="user", content=observation))
        return AgentResult(final_answer=None, steps=steps)

    def _run(self, code: str | None) -> SandboxResult:
        """Run the code, and explain in the output if that was not possible."""
        if code is None:
            return SandboxResult(output=NO_CODE)
        try:
            return self._refuse_wrong_answer(self._sandbox.run(show_last_value(code)))
        except SystemExit:
            return SandboxResult(output=EXIT_CALLED)

    def _refuse_wrong_answer(self, result: SandboxResult) -> SandboxResult:
        """Replace an answer that fails the check by an explanation for the LLM."""
        if result.final_answer is None:
            return result
        problem = self._check_answer(result.final_answer)
        return SandboxResult(output=result.output + problem) if problem else result


def _log_step(step: StepMetrics) -> None:
    logger.debug(
        "Step %d: %.0f s, %d input tokens, %d output tokens, %d retries\n"
        "--- reply\n%s\n--- output\n%s",
        step.step,
        step.request_time_ms / 1000,
        step.input_tokens,
        step.output_tokens,
        step.retries,
        step.llm_output,
        step.sandbox_output,
    )


def _describe_step(
    number: int, reply: LLMReply, request_time: float, code: str | None, result: SandboxResult
) -> StepMetrics:
    return StepMetrics(
        step=number,
        input_tokens=reply.input_tokens,
        output_tokens=reply.output_tokens,
        request_time_ms=request_time * 1000,
        api_url=reply.api_url,
        model_name=reply.model_name,
        llm_output=reply.text,
        sandbox_input=code or "",
        sandbox_output=result.output,
        retries=reply.retries,
    )
