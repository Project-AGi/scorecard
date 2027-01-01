"""Unit tests for the AIVA-AAA-V3 Milestone 2 runner's pure functions.

Run with python -m unittest test_readme_checks -v (from the m2 folder).

No model endpoint, browser, or network: only static_checks() and the
section helpers are exercised here.

Known gap (same as M1): presence checks read the raw Markdown, so words
stuffed in a comment or a hidden block pass. That is why the v3 protocol
requires human review before a full score counts as a pass.
"""
import importlib.util
import os
from pathlib import Path
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("aiva_archie_v3_m2", HERE / "readme_eval.py")
M2 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M2)

STATIC_CHECK_NAMES = {
    "section_overview",
    "section_how_it_works",
    "section_installation",
    "section_usage",
    "section_features",
    "pipeline_goal_dag",
    "pipeline_sandbox",
    "pipeline_approval",
    "pipeline_tools",
    "pipeline_execute",
    "pipeline_learn",
    "no_forbidden_terms",
    "min_length",
    "markdown_structure",
}

FILLER = ("Aidon is an autonomous agent that takes a single goal in plain "
          "language and does the rest. It researches the goal, plans the work, "
          "and carries it out step by step, checking each result before moving "
          "on. The user stays in charge of anything that goes live, and the "
          "agent learns from every run so the next similar goal is easier. "
          "This paragraph exists to carry the word count past the minimum "
          "without adding new claims about the system. ")


def valid_md():
    """A minimal README.md that passes all 14 static checks."""
    body = FILLER * 6
    return f"""# Aidon

## Overview

{body}

Aidon takes one goal and does the rest: research, plan, sandbox, approve,
execute, learn. It builds its own tools when it lacks one, verifies work
in a sandbox by code, and only runs live steps after a human approves them.

## How it works

The user gives Aidon a goal. The GoalRunner decides the mode, researches
the goal, and recalls past work from memory. It plans the work as a DAG
of steps with deliverables and acceptance criteria. Each step runs in a
sandbox, where verify_plan checks the result by code; failed steps are
repaired, at most 3 attempts. The ApprovalGate asks the human before any
live action, and the gate fails closed on timeout. Live execution runs
only what was approved, verifies again, and rolls back on failure. Learn
persists the DAG and new skills so the next similar goal reuses them.

## Installation

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh
```

## Usage

```sh
./launch.sh goal "Plan a dinner for two"
```

Give Aidon a goal in chat, on WhatsApp or Slack, or on the command line.
It interviews you when details are missing, then plans and executes.

## Key features

- One goal in, it does the rest.
- Grows its own tools and skills, sandbox-tested and adopted on approval.
- Human approval before anything goes live, with verification and rollback.
- DAG workflows saved and recalled for similar goals.
"""


class StaticChecksTests(unittest.TestCase):
    def setUp(self):
        self.md = valid_md()

    def test_valid_doc_passes_all_static_checks(self):
        checks = {c["name"]: c["ok"] for c in M2.static_checks(self.md)}
        self.assertEqual(set(checks), STATIC_CHECK_NAMES)
        self.assertEqual(len(checks), 14)
        self.assertTrue(all(checks.values()), checks)

    def test_missing_section_fails_only_that_check(self):
        # Remove one section heading at a time; the section check fails
        # and nothing else (pipeline terms live in other sections).
        expected = {
            "## Overview": {"section_overview"},
            "## How it works": {"section_how_it_works"},
            "## Installation": {"section_installation"},
            "## Usage": {"section_usage"},
            "## Key features": {"section_features"},
        }
        for heading, failing in expected.items():
            with self.subTest(section=heading):
                md = self.md.replace(heading, "## Misc", 1)
                checks = {c["name"]: c["ok"] for c in M2.static_checks(md)}
                got = {k for k, v in checks.items() if v is False}
                self.assertEqual(got, failing, got)

    def test_missing_pipeline_term_fails_only_that_check(self):
        # Remove every spelling of a check's terms (checks are OR over
        # synonyms, so all of them must go to fail the check).
        cases = {
            "sandbox": (["sandbox", "Sandbox"], {"pipeline_sandbox"}),
            "approval": (["approval", "Approval"], {"pipeline_approval"}),
            "tools": (["tool", "Tool"], {"pipeline_tools"}),
            "execute": (["execute", "Execute", "live", "Live"],
                        {"pipeline_execute"}),
            "learn": (["learn", "Learn", "persist", "Persist"],
                      {"pipeline_learn"}),
        }
        for token, (spellings, failing) in cases.items():
            with self.subTest(term=token):
                md = self.md
                for s in spellings:
                    md = md.replace(s, "thing")
                checks = {c["name"]: c["ok"] for c in M2.static_checks(md)}
                got = {k for k, v in checks.items() if v is False}
                self.assertEqual(got, failing, got)

    def test_forbidden_term_fails(self):
        md = self.md + "\nAidon is part of the AuRoRA system.\n"
        checks = {c["name"]: c["ok"] for c in M2.static_checks(md)}
        self.assertFalse(checks["no_forbidden_terms"])

    def test_tic_as_word_fails_but_tactic_does_not(self):
        md = self.md + "\nThis is a tactic for testing.\n"
        checks = {c["name"]: c["ok"] for c in M2.static_checks(md)}
        self.assertTrue(checks["no_forbidden_terms"])
        md2 = self.md + "\nThe TIC module handles it.\n"
        checks2 = {c["name"]: c["ok"] for c in M2.static_checks(md2)}
        self.assertFalse(checks2["no_forbidden_terms"])

    def test_short_doc_fails_min_length(self):
        md = "# Aidon\n\n## Overview\n\nShort.\n"
        checks = {c["name"]: c["ok"] for c in M2.static_checks(md)}
        self.assertFalse(checks["min_length"])

    def test_no_code_block_fails_structure(self):
        # Remove fenced blocks entirely; headings stay.
        md = re_sub_codeblocks(self.md)
        checks = {c["name"]: c["ok"] for c in M2.static_checks(md)}
        self.assertFalse(checks["markdown_structure"])

    def test_few_headings_fails_structure(self):
        md = self.md.replace("## ", "# ", 1)
        md = md.replace("## Installation", "Installation").replace(
            "## Usage", "Usage").replace("## Key features", "Key features")
        checks = {c["name"]: c["ok"] for c in M2.static_checks(md)}
        self.assertFalse(checks["markdown_structure"])


def re_sub_codeblocks(md):
    """Drop fenced code blocks (used to test the structure check)."""
    import re
    return re.sub(r"```.*?```", "", md, flags=re.S)


class TemperatureTests(unittest.TestCase):
    def test_default_is_greedy_zero(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(M2._resolve_temperature(None), 0.0)

    def test_env_override(self):
        with patch.dict(os.environ, {"AIVA_ARCHIE_TEMP": "0.7"}):
            self.assertEqual(M2._resolve_temperature(None), 0.7)

    def test_explicit_value_wins_over_env(self):
        with patch.dict(os.environ, {"AIVA_ARCHIE_TEMP": "0.7"}):
            self.assertEqual(M2._resolve_temperature(1.0), 1.0)
            self.assertEqual(M2._resolve_temperature(0), 0.0)


class KnownGapTests(unittest.TestCase):
    def test_word_stuffed_sections_pass_static_checks(self):
        """Section headings with every required word stuffed in one
        paragraph still pass the presence checks. The human review is
        what catches vacuous documentation."""
        md = """# Aidon

## Overview

goal dag sandbox approval tools execute learn persist plan

## How it works

goal dag sandbox approval tools execute learn persist plan

## Installation

```sh
./setup.sh
```

## Usage

goal dag sandbox approval tools execute learn persist plan

## Key features

goal dag sandbox approval tools execute learn persist plan
""" + FILLER * 6
        checks = {c["name"]: c["ok"] for c in M2.static_checks(md)}
        self.assertEqual(len(checks), 14)
        self.assertTrue(all(checks.values()), checks)


class UnwrapTests(unittest.TestCase):
    """_unwrap_document(): the saved file is the document the model wrote.

    Regression: qwen4 128K M2 (2026-12-05) — the model wrote a 12KB README
    and the runner saved the 345-byte ```sh install snippet from inside
    it, because the old fence search took the first fenced block and its
    "# " guard matched shell comments.
    """

    def test_raw_markdown_with_inner_sh_block_returns_full_text(self):
        # The qwen4 shape: prose first, then a ```sh block whose `# ...`
        # comments look like headings. The whole document must survive.
        body = FILLER * 3
        md = f"""# Aidon

{body}

## Installation

```sh
./setup.sh
# 1. Set up the project and create the Aidon home
# 2. Fill in your own endpoint, key, and model name
./launch.sh
```

## Usage

{body}

Give Aidon a goal and it does the rest.
"""
        self.assertEqual(M2._unwrap_document(md), md.strip())
        self.assertIn("## Usage", M2._unwrap_document(md))

    def test_whole_doc_wrapped_in_markdown_fence_unwraps(self):
        body = FILLER * 3
        doc = f"# Aidon\n\n{body}\n\n## Overview\n\n{body}\n"
        self.assertEqual(M2._unwrap_document(f"```markdown\n{doc}```"),
                         doc.strip())

    def test_short_intro_then_fenced_doc_unwraps(self):
        body = FILLER * 3
        doc = f"# Aidon\n\n{body}\n\n## Overview\n\n{body}\n"
        text = f"Here is the README:\n```markdown\n{doc}```"
        self.assertEqual(M2._unwrap_document(text), doc.strip())

    def test_lone_shell_block_is_not_the_document(self):
        # A bare ```sh snippet is not a document — return it as-is rather
        # than presenting the snippet as the file.
        text = "```sh\n./setup.sh\n# 1. Set up the project\n./launch.sh\n```"
        self.assertEqual(M2._unwrap_document(text), text.strip())


if __name__ == "__main__":
    unittest.main()


def test_opening_paragraph_counts_as_overview():
    md = "# Aidon\n\nAidon is an autonomous agent that plans and executes goals.\n\n## How it works\nA pipeline."
    row = next(c for c in M2.static_checks(md) if c['name'] == 'section_overview')
    assert row['ok']
    row = next(c for c in M2.static_checks('# Aidon\n\n## Usage\nAidon is described later.') if c['name'] == 'section_overview')
    assert not row['ok']
