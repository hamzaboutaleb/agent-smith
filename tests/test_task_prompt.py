from agent_mbpp.task import MBPPTaskInput
from agent_mbpp.task_prompt import build_task_prompt


def test_prompt_contains_everything_about_the_exercise():
    task = MBPPTaskInput(
        task_id=1,
        task_definition="Write a function that rounds a number up.",
        function_definition="def round_up(number):",
        test_imports=["import math"],
        test_list=["assert round_up(1.5) == math.ceil(1.5)", "assert round_up(3) == 3"],
    )

    prompt = build_task_prompt(task)

    assert task.task_definition in prompt
    assert task.function_definition in prompt
    for line in task.test_imports + task.test_list:
        assert line in prompt
