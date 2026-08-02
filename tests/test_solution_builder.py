from agent.agent import AgentResult
from agent.solution import StepMetrics
from agent.solution_builder import build_solution

STEPS = [
    StepMetrics(step=1, input_tokens=10, output_tokens=5, request_time_ms=100, retries=2),
    StepMetrics(step=2, input_tokens=20, output_tokens=6, request_time_ms=100),
]


def build(final_answer):
    result = AgentResult(final_answer=final_answer, steps=STEPS)
    return build_solution("7", "mbpp", result, system_prompt="Rules", total_time=1.5)


def test_solution_contains_the_answer_and_the_totals():
    solution = build("def f(): ...")

    assert (solution.success, solution.solution, solution.error) == (True, "def f(): ...", None)
    assert (solution.total_input_tokens, solution.total_output_tokens) == (30, 11)
    assert (solution.iterations, solution.total_requests) == (2, 4)


def test_solution_explains_that_there_is_no_answer():
    solution = build(None)

    assert (solution.success, solution.solution) == (False, "")
    assert solution.error == "No final answer after 2 steps."
