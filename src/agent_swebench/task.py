"""The bug that the agent has to repair."""

from pydantic import BaseModel


class SWEBenchTaskInput(BaseModel):
    """One bug to repair in a real project."""

    instance_id: str
    problem_statement: str
    docker_image: str
    eval_script: str
    hints_text: str = ""
    repo: str = ""
