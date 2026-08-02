"""The loop between the LLM and the sandbox."""

from agent.code_extractor import extract_code
from agent.llm import LLM, ChatMessage
from sandbox.result import SandboxResult
from sandbox.sandbox import Sandbox

NO_CODE = "No code was found in your reply. Write it between ```python and ```."
NO_OUTPUT = "Your code ran without errors, but it printed nothing. Use print() to see a value."
EXIT_CALLED = "Your code called exit(). All variables were lost. Call final_answer() to finish."


class Agent:
    """Solves a task by letting an LLM write code and see its result."""

    def __init__(self, llm: LLM, sandbox: Sandbox, system_prompt: str) -> None:
        self._llm = llm
        self._sandbox = sandbox
        self._system_prompt = system_prompt

    def solve(self, task: str, max_steps: int) -> str | None:
        """Return the final answer, or None if there is none after the last step."""
        messages = [
            ChatMessage(role="system", content=self._system_prompt),
            ChatMessage(role="user", content=task),
        ]
        for _ in range(max_steps):
            reply = self._llm.complete(messages)
            result = self._run(reply.text)
            if result.final_answer is not None:
                return result.final_answer
            messages.append(ChatMessage(role="assistant", content=reply.text))
            observation = f"Observation: {result.output or NO_OUTPUT}"
            messages.append(ChatMessage(role="user", content=observation))
        return None

    def _run(self, reply: str) -> SandboxResult:
        """Run the code of the reply, and explain in the output if that was not possible."""
        code = extract_code(reply)
        if code is None:
            return SandboxResult(output=NO_CODE)
        try:
            return self._sandbox.run(code)
        except SystemExit:
            return SandboxResult(output=EXIT_CALLED)
