"""The rules that the LLM receives before its task."""

RULES = """\
You solve tasks by writing Python code, one step at a time.

In each step, write one short thought, then one code block:

Thought: what you will do next, and why
```python
# your code
```

Then stop. You will receive an observation: what your code printed, or its error.
Never guess an observation. When you are sure, call final_answer()."""

EXAMPLE = """\
Example:

Task: How many times does the letter "s" appear in "mississippi"?

Thought: I will count the letter with Python.
```python
print("mississippi".count("s"))
```

Observation: 4

Thought: The code printed 4, so I can answer.
```python
final_answer("4")
```"""


def build_system_prompt(manual: str) -> str:
    """Put the rules, an example and the sandbox manual together."""
    return "\n\n".join([RULES, EXAMPLE, manual])
