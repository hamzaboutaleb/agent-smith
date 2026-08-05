"""Turns an exercise into a message for the LLM."""

from agent_mbpp.task import MBPPTaskInput

HAND_IN = """\
Answer with one single code block, in this form:
```python
solution = r'''
# your whole function
'''
print(run_tests(solution, {tests}))
```
Write the function only once. When all tests pass, call final_answer(solution)."""


def build_task_prompt(task: MBPPTaskInput) -> str:
    """Describe the exercise, its tests, and how to hand in the solution."""
    parts = [
        task.task_definition,
        f"It must start with:\n{task.function_definition}",
        "\n".join(["It must pass these tests:", *task.test_list]),
    ]
    if task.test_imports:
        parts.append("\n".join(["Your solution must include these imports:", *task.test_imports]))
    return "\n\n".join([*parts, HAND_IN.format(tests=task.test_list)])
