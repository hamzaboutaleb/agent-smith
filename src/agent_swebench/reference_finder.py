"""Prints where a name is used: reference_finder.py NAME FILE LINE.

It runs on its own next to the project, so it must also work with an old Python.
"""

import os
import re
import sys

import jedi


def find_references(name, filepath, line):
    """Ask jedi for the uses of the name that stands in this line."""
    with open(filepath, encoding="utf-8", errors="replace") as file:
        text = "".join(file.read().split("\n")[line - 1 : line])  # empty after the last line
    position = re.search(r"\b{}\b".format(re.escape(name)), text)
    if position is None:
        sys.exit("'{}' is not in line {}: {}".format(name, line, text))
    script = jedi.Script(
        path=os.path.abspath(filepath),
        project=jedi.Project(os.getcwd()),
        environment=jedi.InterpreterEnvironment(),
    )
    return script.get_references(line, position.start())


def main():
    name, filepath, line = sys.argv[1:]
    if not os.path.isfile(filepath):
        sys.exit("There is no file '{}'".format(filepath))
    for use in find_references(name, filepath, int(line)):
        if use.module_path:  # Python's built-in modules have no file
            print("{}:{} {}".format(use.module_path, use.line, use.get_line_code().rstrip()))


if __name__ == "__main__":
    main()
