from agent_swebench.task import SWEBenchTaskInput
from agent_swebench.task_prompt import build_task_prompt


def make_task(**optional):
    return SWEBenchTaskInput(
        instance_id="a__a-1",
        problem_statement="add({1}) fails",
        docker_image="image",
        eval_script="pytest",
        **optional,
    )


def test_prompt_contains_the_bug_and_the_hints_if_there_are_any():
    with_hints = build_task_prompt(make_task(hints_text="look at add.py", repo="a/a"))

    assert "in a/a:\n\nadd({1}) fails" in with_hints
    assert "Hints:\nlook at add.py" in with_hints
    assert "Hints" not in build_task_prompt(make_task())
