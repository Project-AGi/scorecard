"""Unit tests for the AIVA-AAA-V3 Milestone 1 runner's _unwrap_document().

Run with python -m unittest test_archie_unwrap -v (from the m1 folder).

No model endpoint, browser, or network: only the pure document-unwrap
helper is exercised here. M1 has no static-checks test file; this file
covers the extractor fix only.

Regression: the old fence search took the first fenced block and its
"# " guard matched shell comments, so a document with an early ```sh
block could be saved as the snippet instead of the document (the M2
shape: qwen4 128K, 2026-12-05, a 12KB README saved as 345 bytes).
"""
import importlib.util
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("aiva_archie_v3_m1", HERE / "archie_eval.py")
M1 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M1)

BODY = ("Aidon is an autonomous agent that takes a single goal in plain "
        "language and does the rest. It researches the goal, plans the work, "
        "and carries it out step by step, checking each result before moving "
        "on. " * 6)


def valid_doc():
    """A long Markdown document with an inner ```sh block."""
    return f"""# Aidon — Goal-Execution Architecture

{BODY}

## GoalRunner

The GoalRunner decides the mode and researches the goal.

```mermaid
flowchart TD
    Goal --> Plan
    Plan --> Sandbox
    Sandbox --> Repair
    Repair --> Sandbox
```

## Sandbox

{BODY}

## Installation

```sh
./setup.sh
# 1. Set up the project and create the Aidon home
# 2. Fill in your own endpoint, key, and model name
./launch.sh
```

## Learn

{BODY}
"""


class UnwrapTests(unittest.TestCase):
    def test_raw_markdown_with_inner_sh_block_returns_full_text(self):
        md = valid_doc()
        self.assertEqual(M1._unwrap_document(md), md.strip())
        self.assertIn("## Learn", M1._unwrap_document(md))

    def test_whole_doc_wrapped_in_markdown_fence_unwraps(self):
        doc = valid_doc()
        self.assertEqual(M1._unwrap_document(f"```markdown\n{doc}```"),
                         doc.strip())

    def test_short_intro_then_fenced_doc_unwraps(self):
        doc = valid_doc()
        text = f"Here is the architecture:\n```markdown\n{doc}```"
        self.assertEqual(M1._unwrap_document(text), doc.strip())

    def test_lone_shell_block_is_not_the_document(self):
        text = "```sh\n./setup.sh\n# 1. Set up the project\n./launch.sh\n```"
        self.assertEqual(M1._unwrap_document(text), text.strip())


if __name__ == "__main__":
    unittest.main()
