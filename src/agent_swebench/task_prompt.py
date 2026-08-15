"""Turns a bug report into a message for the LLM."""

from agent_swebench.task import SWEBenchTaskInput

INSTRUCTIONS = """\
The repository is in /testbed. Repair the bug in its source code, not in its tests.
1. Start with print(run_tests()). The traceback of a failing test shows where to look.
2. Find the code with search_code or search_function_or_class_definition_in_code.
3. Read only the lines you need: print(read_file(path, start_line, end_line)).
4. Change it with edit_file. Keep the change small.
5. Check it in the same code block as the edit: print(run_tests()).
6. When the tests pass, call final_answer(get_patch()).
Tools return text, so print it to see it. Never use git add, commit, checkout or stash."""


def build_task_prompt(task: SWEBenchTaskInput) -> str:
    """Describe the bug and how to repair it."""
    parts = [f"Repair this bug in {task.repo or 'the project'}:", task.problem_statement]
    if task.hints_text:
        parts.append(f"Hints:\n{task.hints_text}")
    return "\n\n".join([*parts, INSTRUCTIONS])
