"""Greet by name. Fix the bug so the test suite passes."""


def greet(name):
    n = name.strip()
    if not n:
        return "Hello, stranger!"
    return f"Hello, {n}!"
