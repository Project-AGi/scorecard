"""Greet by name. Fix the bug so the test suite passes."""


def greet(name):
    name = (name or "").strip()
    if not name:
        return "Hello, stranger!"
    return f"Hello, {name}!"
