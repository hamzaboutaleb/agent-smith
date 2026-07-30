"""The loop between the LLM and the sandbox."""

from agent.code_extractor import extract_code
from agent.llm import LLM, ChatMessage
from sandbox.sandbox import Sandbox

NO_CODE = "No code was found in your reply. Write it between ```python and ```."


class Agent:
    """Solves a task by letting an LLM write code and see its result."""

    def __init__(self, llm: LLM, sandbox: Sandbox) -> None:
        self._llm = llm
        self._sandbox = sandbox

    def solve(self, task: str, max_steps: int) -> str | None:
        """Return the final answer, or None if there is none after the last step."""
        messages = [ChatMessage(role="user", content=task)]
        for _ in range(max_steps):
            reply = self._llm.complete(messages)
            code = extract_code(reply)
            if code is None:
                observation = NO_CODE
            else:
                result = self._sandbox.run(code)
                if result.final_answer is not None:
                    return result.final_answer
                observation = result.output
            messages.append(ChatMessage(role="assistant", content=reply))
            messages.append(ChatMessage(role="user", content=observation))
        return None
