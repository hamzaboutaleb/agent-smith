"""The loop between the LLM and the sandbox."""

import time

from pydantic import BaseModel

from agent.code_extractor import extract_code
from agent.llm import LLM, ChatMessage, LLMReply
from agent.solution import StepMetrics
from sandbox.result import SandboxResult
from sandbox.sandbox import Sandbox

NO_CODE = "No code was found in your reply. Write it between ```python and ```."
NO_OUTPUT = "Your code ran without errors, but it printed nothing. Use print() to see a value."
EXIT_CALLED = "Your code called exit(). All variables were lost. Call final_answer() to finish."


class AgentResult(BaseModel):
    """The answer of the agent, and the steps that led to it."""

    final_answer: str | None
    steps: list[StepMetrics]


class Agent:
    """Solves a task by letting an LLM write code and see its result."""

    def __init__(self, llm: LLM, sandbox: Sandbox, system_prompt: str) -> None:
        self._llm = llm
        self._sandbox = sandbox
        self._system_prompt = system_prompt

    def solve(self, task: str, max_steps: int) -> AgentResult:
        """Work until there is a final answer, or until the last step."""
        steps = []
        messages = [
            ChatMessage(role="system", content=self._system_prompt),
            ChatMessage(role="user", content=task),
        ]
        for number in range(1, max_steps + 1):
            started = time.perf_counter()
            reply = self._llm.complete(messages)
            request_time = time.perf_counter() - started
            code = extract_code(reply.text)
            result = self._run(code)
            steps.append(_describe_step(number, reply, request_time, code, result))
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
            return self._sandbox.run(code)
        except SystemExit:
            return SandboxResult(output=EXIT_CALLED)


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
