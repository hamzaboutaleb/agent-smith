from agent.code_extractor import extract_code


def test_code_is_taken_out_of_the_text():
    reply = "I will add them.\n```python\nprint(1 + 2)\n```\nDone."

    assert extract_code(reply) == "print(1 + 2)\n"


def test_only_the_first_block_is_used():
    reply = "```python\na = 1\n```\nIt printed 5.\n```python\nb = 2\n```"

    assert extract_code(reply) == "a = 1\n"


def test_reply_without_code_gives_none():
    assert extract_code("I need to think more.") is None
