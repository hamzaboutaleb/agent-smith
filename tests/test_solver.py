from agent.llm import LLMReply
from agent_mbpp.solver import solve_exercise
from agent_mbpp.task import MBPPTaskInput

TASK = MBPPTaskInput(
    task_id=7,
    task_definition="Write a function that adds two numbers.",
    function_definition="def add(a, b):",
    test_list=["assert add(1, 2) == 3"],
)
WRITE_AND_TEST = """```python
solution = "def add(a, b): return a + b"
print(run_tests(solution, ["assert add(1, 2) == 3"]))
```"""
HAND_IN = "```python\nfinal_answer(solution)\n```"


class FakeLLM:
    def __init__(self, replies):
        self._replies = iter(replies)

    def complete(self, messages):
        return LLMReply(text=next(self._replies), input_tokens=10, output_tokens=5)


def test_exercise_is_solved_with_the_real_tools():
    solution = solve_exercise(TASK, FakeLLM([WRITE_AND_TEST, HAND_IN]), max_steps=5)

    assert (solution.task_id, solution.benchmark, solution.success) == ("7", "mbpp", True)
    assert solution.solution == "def add(a, b): return a + b"
    assert '"success": true' in solution.steps[0].sandbox_output
    assert "run_tests" in solution.system_prompt
