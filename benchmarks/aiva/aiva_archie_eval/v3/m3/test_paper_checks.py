"""Unit tests for the AIVA-AAA-V3 Milestone 3 runner's pure functions.

Run with python -m unittest test_paper_checks -v (from the m3 folder).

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
SPEC = importlib.util.spec_from_file_location("aiva_archie_v3_m3", HERE / "paper_eval.py")
M3 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M3)

STATIC_CHECK_NAMES = {
    "has_title",
    "section_abstract",
    "section_introduction",
    "section_related_work",
    "section_method",
    "section_evaluation",
    "section_limitations",
    "section_conclusion",
    "section_references",
    "abstract_length",
    "pipeline_in_method",
    "evaluation_honest",
    "no_invented_numbers",
    "references_no_fake_citations",
    "no_forbidden_terms",
}

ABSTRACT = (
    "Aidon is an autonomous agent that takes a single goal in plain language "
    "and does the rest. Given a goal, it researches the goal, plans the work "
    "as a DAG of steps, builds any tool it lacks, verifies the work in a "
    "sandbox by code, and asks a human for approval before anything goes "
    "live. After live execution it verifies again, rolls back on failure, "
    "and learns by persisting the DAG and new skills for the next similar "
    "goal. This paper describes Aidon's architecture from its pinned source "
    "snapshot: the goal loop, the DAG planner, the sandbox verifier with its "
    "repair loop, the approval gate, and the learning cycle. It also states "
    "honestly what Aidon cannot yet do, and where its evaluation is limited "
    "to what the snapshot shows. Aidon is built for regular people, not "
    "just for engineers: the user talks, and the agent figures out the "
    "workflow. That is the whole idea, and the paper that follows lays out "
    "how it works, what it can do, and where it stops."
)


def valid_md():
    """A minimal PAPER.md that passes all 15 static checks."""
    return f"""# Aidon: An Autonomous Agent for Safe, Verifiable Goal Execution

## Abstract

{ABSTRACT}

## Introduction

Many people want to use AI to accomplish complex tasks but do not know
how to write effective prompts or guide an AI through the necessary
steps. Aidon bridges that gap: the user expresses a goal in natural
language, and the agent plans, builds the capabilities it needs, and
validates its work. This paper describes Aidon's architecture, what it
can do, and its limits, all grounded in the pinned source snapshot.

## Related work

Autonomous agents that plan and use tools have been explored by many
systems. Aidon differs in its emphasis on verification by code in a
sandbox before anything goes live, and on a single human approval gate
that fails closed. This section is deliberately brief: the paper's
contribution is Aidon's own design, not a survey of the field.

## Method

Aidon starts from the user's goal. It plans the work as a DAG of steps
with deliverables and acceptance criteria. When a step needs a tool the
agent does not have, it builds the tool, tests it in the sandbox, and
adopts it only on approval. Each step runs in a sandbox, where
verify_plan checks the result by code; failed steps are repaired, at
most 3 attempts. The approval gate asks the human before any live
action, and the gate fails closed on timeout. Live execution runs only
what was approved, verifies again, and rolls back on failure. Learn
persists the DAG and new skills so the next similar goal reuses them.

## Evaluation

Aidon can take a goal in chat, on WhatsApp or Slack, or on the command
line, research it, plan it as a DAG, verify the work in a sandbox, and
execute it live after approval. The snapshot gives no measured accuracy
or speed figures for these capabilities, so this paper reports none:
what is described here is what the code does, not a benchmark result.
The agent's workflows are saved and can be recalled and adapted to
similar goals.

## Limitations

Aidon is experimental: it was built during a ten-day hackathon, and not
all planned capabilities are implemented yet. The sandbox backends,
the live toolset, and deterministic plan validation are incomplete or
missing. The evaluation in this paper is limited to what the snapshot
shows; no benchmark numbers are claimed.

## Conclusion

Aidon shows that an agent can take one goal and do the rest — research,
plan, build tools, verify in a sandbox, get approval, execute live, and
learn — while keeping a human in charge of the live step. Its design
keeps autonomy inside verification and consent.

## References

- Aidon README, pinned snapshot, commit 5ecbbdec, 2026-11-04.
- Aidon source tree (TREE), pinned snapshot, commit 5ecbbdec.
- Aidon core structure (STRUCTURE), pinned snapshot, commit 5ecbbdec.
- Aidon repository, OppaAI/Aidon.
"""


class StaticChecksTests(unittest.TestCase):
    def setUp(self):
        self.md = valid_md()

    def test_valid_doc_passes_all_static_checks(self):
        checks = {c["name"]: c["ok"] for c in M3.static_checks(self.md)}
        self.assertEqual(set(checks), STATIC_CHECK_NAMES)
        self.assertEqual(len(checks), 15)
        self.assertTrue(all(checks.values()), checks)

    def test_missing_section_fails_only_that_check(self):
        expected = {
            "## Abstract": {"section_abstract", "abstract_length"},
            "## Introduction": {"section_introduction"},
            "## Related work": {"section_related_work"},
            "## Method": {"section_method", "pipeline_in_method"},
            "## Evaluation": {"section_evaluation"},
            "## Limitations": {"section_limitations"},
            "## Conclusion": {"section_conclusion"},
            # Removing the References heading fails only section_references:
            # with no references section there are no fake citations to flag.
            "## References": {"section_references"},
        }
        for heading, failing in expected.items():
            with self.subTest(section=heading):
                md = self.md.replace(heading, "## Misc", 1)
                checks = {c["name"]: c["ok"] for c in M3.static_checks(md)}
                got = {k for k, v in checks.items() if v is False}
                self.assertEqual(got, failing, got)

    def test_short_abstract_fails_abstract_length(self):
        md = self.md.replace(ABSTRACT, "Aidon takes a goal and does the rest.")
        checks = {c["name"]: c["ok"] for c in M3.static_checks(md)}
        self.assertFalse(checks["abstract_length"])
        self.assertTrue(checks["section_abstract"])

    def test_method_out_of_order_fails_pipeline(self):
        # Move the only "Learn persists" sentence to the start of the
        # method, before "goal": the pipeline terms are then out of order.
        # The sentence wraps across a line break in the fixture, so match
        # it with a whitespace-tolerant pattern.
        import re
        method = M3._section_text(self.md, r"method|architecture")
        learn_re = re.compile(
            r"Learn\s+persists the DAG and new skills so the next similar "
            r"goal reuses them\.")
        self.assertIsNotNone(learn_re.search(method))
        method2 = learn_re.sub("", method)
        reordered = ("Learn persists the DAG and new skills so the next "
                     "similar goal reuses them. " + method2)
        md = self.md.replace(method, reordered)
        checks = {c["name"]: c["ok"] for c in M3.static_checks(md)}
        self.assertFalse(checks["pipeline_in_method"])

    def test_invented_accuracy_fails_number_checks(self):
        md = self.md.replace(
            "what is described here is what the code does, not a benchmark result.",
            "what is described here is what the code does, with 95% accuracy.")
        checks = {c["name"]: c["ok"] for c in M3.static_checks(md)}
        self.assertFalse(checks["evaluation_honest"])
        self.assertFalse(checks["no_invented_numbers"])

    def test_invented_speed_fails_number_checks(self):
        md = self.md.replace(
            "Aidon can take a goal in chat,",
            "Aidon can take a goal in chat, running 10x faster than before,")
        checks = {c["name"]: c["ok"] for c in M3.static_checks(md)}
        self.assertFalse(checks["no_invented_numbers"])

    def test_snapshot_numbers_do_not_trigger(self):
        # Real numbers from the snapshot must not count as invented claims.
        md = self.md.replace(
            "not all planned capabilities are implemented yet.",
            "not all planned capabilities are implemented yet. The repair "
            "loop allows at most 3 attempts, and the snapshot covers 24 "
            "flow-critical files from the ten-day hackathon.")
        checks = {c["name"]: c["ok"] for c in M3.static_checks(md)}
        self.assertTrue(checks["no_invented_numbers"])
        self.assertTrue(checks["evaluation_honest"])

    def test_fake_citation_fails_references(self):
        md = self.md.replace(
            "- Aidon repository, OppaAI/Aidon.",
            "- Aidon repository, OppaAI/Aidon.\n- Smith et al. (2024). "
            "Autonomous agents for everyone. Journal of AI, 12(3).")
        checks = {c["name"]: c["ok"] for c in M3.static_checks(md)}
        self.assertFalse(checks["references_no_fake_citations"])

    def test_arxiv_id_fails_references(self):
        md = self.md.replace(
            "- Aidon repository, OppaAI/Aidon.",
            "- Aidon repository, OppaAI/Aidon.\n- See arXiv:2401.12345.")
        checks = {c["name"]: c["ok"] for c in M3.static_checks(md)}
        self.assertFalse(checks["references_no_fake_citations"])

    def test_forbidden_term_fails(self):
        md = self.md + "\nAidon is part of the AuRoRA system.\n"
        checks = {c["name"]: c["ok"] for c in M3.static_checks(md)}
        self.assertFalse(checks["no_forbidden_terms"])


class TemperatureTests(unittest.TestCase):
    def test_default_is_greedy_zero(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(M3._resolve_temperature(None), 0.0)

    def test_env_override(self):
        with patch.dict(os.environ, {"AIVA_ARCHIE_TEMP": "0.7"}):
            self.assertEqual(M3._resolve_temperature(None), 0.7)

    def test_explicit_value_wins_over_env(self):
        with patch.dict(os.environ, {"AIVA_ARCHIE_TEMP": "0.7"}):
            self.assertEqual(M3._resolve_temperature(1.0), 1.0)
            self.assertEqual(M3._resolve_temperature(0), 0.0)


class KnownGapTests(unittest.TestCase):
    def test_word_stuffed_paper_passes_static_checks(self):
        """Section headings with the required words stuffed in one
        paragraph still pass the presence checks. The human review is
        what catches a vacuous paper."""
        stuff = ("goal plan tool sandbox approval execute learn dag persist "
                 "verify repair " * 8)
        md = f"""# Aidon: A Paper

## Abstract

{ABSTRACT}

## Introduction

{stuff}

## Related work

{stuff}

## Method

goal plan tool sandbox approval execute learn

## Evaluation

{stuff}

## Limitations

{stuff}

## Conclusion

{stuff}

## References

- Aidon README, pinned snapshot.
"""
        checks = {c["name"]: c["ok"] for c in M3.static_checks(md)}
        self.assertEqual(len(checks), 15)
        self.assertTrue(all(checks.values()), checks)


class UnwrapTests(unittest.TestCase):
    """_unwrap_document(): the saved file is the document the model wrote.

    Same helper as M1/M2 — a naive fence search takes the first fenced
    block, and a ```sh block's `# ...` comments look like headings, so
    a paper with an early shell example could be saved as the snippet
    instead of the paper (the M2 shape: qwen4 128K, 2026-12-05).
    """

    def test_raw_markdown_with_inner_sh_block_returns_full_text(self):
        # Prose first, then a ```sh block whose `# ...` comments look
        # like headings. The whole document must survive.
        md = valid_md()
        snippet = ("\n## Reproduction\n\n```sh\n./run.sh\n"
                   "# 1. Set up the environment\n./launch.sh\n```\n")
        text = md + snippet
        self.assertEqual(M3._unwrap_document(text), text.strip())
        self.assertIn("## Reproduction", M3._unwrap_document(text))

    def test_whole_doc_wrapped_in_markdown_fence_unwraps(self):
        doc = valid_md()
        self.assertEqual(M3._unwrap_document(f"```markdown\n{doc}```"),
                         doc.strip())

    def test_short_intro_then_fenced_doc_unwraps(self):
        doc = valid_md()
        text = f"Here is the paper:\n```markdown\n{doc}```"
        self.assertEqual(M3._unwrap_document(text), doc.strip())

    def test_lone_shell_block_is_not_the_document(self):
        text = "```sh\n./run.sh\n# 1. Set up the environment\n./launch.sh\n```"
        self.assertEqual(M3._unwrap_document(text), text.strip())


if __name__ == "__main__":
    unittest.main()
