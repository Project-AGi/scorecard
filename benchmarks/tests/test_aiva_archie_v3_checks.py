"""Unit tests for the AIVA-AAA-V3 runner's pure functions.

Run with python -m unittest discover -s benchmarks/tests -v.

No model endpoint, browser, or network: only static_checks(),
extract_mermaid() and prose_text() are exercised here. The mermaid render
check needs `mmdc` installed; when it is absent the check records
ok=None (not-run), which the tests pin below.

Known gap pinned by test_word_stuffed_blank_diagram_passes_static_checks:
the component and prose checks read labels and text, so words stuffed in
a comment, a hidden block, or one overloaded node pass them. The graph
checks (mode branch, repair loop, gate-before-live) now catch a diagram
with no real structure — but they cannot tell a correct-looking diagram
from a wrong one. That is why the v3 protocol requires human review
before a full score counts as a pass.
"""
import importlib.util
import os
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "aiva" / "aiva_archie_eval" / "v3"
SPEC = importlib.util.spec_from_file_location("aiva_archie_eval_v3", ROOT / "m1" / "archie_eval.py")
ARCHIE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ARCHIE)

STATIC_CHECK_NAMES = {
    "has_mermaid_block",
    "mermaid_renders",
    "diagram_has_goalrunner",
    "diagram_has_dag",
    "diagram_has_sandbox",
    "diagram_has_verify_plan",
    "diagram_has_approvalgate",
    "diagram_has_memory",
    "diagram_has_learn",
    "diagram_mode_decision",
    "diagram_repair_loop",
    "diagram_gate_before_live",
    "prose_present",
    "prose_mode_decision",
    "prose_verify",
    "prose_repair_loop",
    "prose_gate_before_live",
    "prose_learn",
}


def check_map(md):
    """static_checks() returns a list of {name, ok, detail} dicts."""
    return {c["name"]: c["ok"] for c in ARCHIE.static_checks(md)}


def valid_md():
    """A minimal ARCHITECTURE.md that passes all 18 static checks
    (render check aside: it is None when mmdc is absent)."""
    prose = (
        "Aidon takes a single goal from the user and does the rest. The GoalRunner "
        "first decides the mode: Ask runs an interview until a verified spec exists, "
        "Plan is the default path, and Execute skips straight ahead when the goal is "
        "already concrete. Research and hybrid memory recall then feed planning, so a "
        "recalled past DAG can be adapted instead of starting from nothing. The plan "
        "runs in the sandbox, where verify_plan checks the result by code rather than "
        "by assertion. If verification fails, the repair loop fixes only the failed "
        "steps and tries the sandbox again, at most 3 attempts, and then the run fails "
        "with a report. The ApprovalGate stands before any live step: one human decision, "
        "fail-closed on timeout or rejection, stands between sandbox verification and "
        "live execution. After live execution the run verifies again, rolls back on "
        "failure, and Learn persists the DAG and any new skills so the next similar "
        "goal reuses them instead of starting over. That is the whole loop, from one "
        "plain goal to a done report, with a human in charge of the live step."
    )
    return f"""# Architecture

## Diagram

```mermaid
flowchart TD
    U([User goal]) --> M[main.py]
    M --> G[GoalRunner]
    G --> MO{{Mode? Ask Plan Execute}}
    MO --> R[Research + Memory recall]
    R --> P[Plan as DAG]
    P --> X[Sandbox run]
    X --> V[verify_plan]
    V -->|Fail| RP[Repair]
    RP -->|retry| X[Sandbox run]
    V -->|Fail, attempts exhausted| DN([Done + report])
    V -->|Pass| AP[ApprovalGate]
    AP --> DEC{{Approved?}}
    DEC -->|approve| L[Live execution]
    DEC -->|reject or timeout| DN([Done + report])
    L --> VL[Verify + rollback]
    VL --> LN[Learn persist DAG]
    LN --> DN([Done + report])
```

## How it works

{prose}
"""


class ParseMermaidTests(unittest.TestCase):
    def test_nodes_edges_and_diamonds(self):
        g = ARCHIE.parse_mermaid(
            "flowchart TD\n"
            "    A[GoalRunner] --> B{Mode?}\n"
            "    B -->|Ask| C[Ask]\n"
            "    B -->|Plan| D[Plan]\n"
            "    C --> E[Sandbox]\n")
        self.assertEqual(g["nodes"]["A"], "GoalRunner")
        self.assertEqual(g["nodes"]["B"], "Mode?")
        self.assertIn("B", g["diamonds"])
        self.assertNotIn("A", g["diamonds"])
        self.assertIn(("A", "B"), g["edges"])
        self.assertIn(("B", "C"), g["edges"])
        self.assertIn(("B", "D"), g["edges"])

    def test_bare_ids_are_nodes_and_chains_link(self):
        g = ARCHIE.parse_mermaid("flowchart TD\n    Sandbox --> verify_plan --> Repair\n")
        self.assertEqual(g["nodes"]["Sandbox"], "Sandbox")
        self.assertIn(("Sandbox", "verify_plan"), g["edges"])
        self.assertIn(("verify_plan", "Repair"), g["edges"])

    def test_multi_target_ampersand_and_comments_ignored(self):
        g = ARCHIE.parse_mermaid(
            "flowchart TD\n"
            "    %% a comment with Sandbox in it\n"
            "    A --> B & C\n"
            "    subgraph S\n"
            "    B --> D\n"
            "    end\n")
        self.assertIn(("A", "B"), g["edges"])
        self.assertIn(("A", "C"), g["edges"])
        self.assertIn(("B", "D"), g["edges"])
        self.assertNotIn("Sandbox", str(g["nodes"]))

    def test_repair_loop_needs_both_directions(self):
        # Sandbox -> verify -> Repair -> Sandbox: a real cycle.
        cyclic = ARCHIE.parse_mermaid(
            "flowchart TD\n    S[Sandbox] --> V[verify] --> R[Repair] --> S\n")
        self.assertTrue(ARCHIE._reachable(cyclic, "S", "R"))
        self.assertTrue(ARCHIE._reachable(cyclic, "R", "S"))
        # Without the loop-back edge there is no cycle.
        open_chain = ARCHIE.parse_mermaid(
            "flowchart TD\n    S[Sandbox] --> V[verify] --> R[Repair]\n")
        self.assertTrue(ARCHIE._reachable(open_chain, "S", "R"))
        self.assertFalse(ARCHIE._reachable(open_chain, "R", "S"))


class StaticChecksTests(unittest.TestCase):
    def setUp(self):
        self.md = valid_md()

    def test_valid_doc_passes_all_static_checks(self):
        checks = check_map(self.md)
        self.assertEqual(set(checks), STATIC_CHECK_NAMES)
        self.assertEqual(len(checks), 18)
        # mermaid_renders is True only when mmdc is installed; otherwise
        # it is None (not-run), never a false pass.
        render = checks.pop("mermaid_renders")
        self.assertIn(render, (True, None), checks)
        self.assertTrue(all(checks.values()), checks)

    def test_missing_mermaid_block_fails_diagram_checks(self):
        md = self.md.replace("```mermaid", "```text", 1)
        checks = check_map(md)
        self.assertFalse(checks["has_mermaid_block"])
        self.assertFalse(checks["mermaid_renders"])
        self.assertFalse(checks["diagram_has_goalrunner"])

    def test_missing_component_fails_only_that_check(self):
        # Expected failures per removed component: the component check
        # itself, plus the structure check that depends on it (the repair
        # loop needs a Sandbox to return to; gate-before-live needs the
        # ApprovalGate to order against).
        expected = {
            "GoalRunner": {"diagram_has_goalrunner"},
            "DAG": {"diagram_has_dag"},
            "Sandbox": {"diagram_has_sandbox", "diagram_repair_loop"},
            "verify_plan": {"diagram_has_verify_plan"},
            "ApprovalGate": {"diagram_has_approvalgate",
                             "diagram_gate_before_live"},
            "Memory": {"diagram_has_memory"},
            "Learn": {"diagram_has_learn"},
        }
        tokens = {
            "GoalRunner": "diagram_has_goalrunner",
            "DAG": "diagram_has_dag",
            "Sandbox": "diagram_has_sandbox",
            "verify_plan": "diagram_has_verify_plan",
            "ApprovalGate": "diagram_has_approvalgate",
            "Memory": "diagram_has_memory",
            "Learn": "diagram_has_learn",
        }
        for token, check in tokens.items():
            with self.subTest(component=token):
                # Remove every diagram occurrence (Sandbox appears twice:
                # the node and the repair-loop return edge).
                diagram = self.md.split("```mermaid")[1].split("```")[0]
                md = self.md.replace(diagram, diagram.replace(token, "Thing"))
                checks = check_map(md)
                failing = {k for k, v in checks.items() if v is False}
                self.assertEqual(failing, expected[token], failing)

    def test_gate_after_live_fails_gate_checks(self):
        # Swap the gate and live nodes in the diagram only.
        md = self.md.replace(
            "AP[ApprovalGate]\n    AP --> DEC{Approved?}\n    DEC -->|approve| L[Live execution]",
            "AP[Live execution]\n    AP --> DEC{Approved?}\n    DEC -->|approve| L[ApprovalGate]")
        checks = check_map(md)
        self.assertFalse(checks["diagram_gate_before_live"])

    def test_repair_loop_without_loopback_edge_fails(self):
        # Same valid diagram, but the repair node no longer points back
        # to the sandbox: the cycle is gone, so the loop check must fail.
        md = self.md.replace("    RP -->|retry| X[Sandbox run]",
                             "    RP -->|retry| Z[Give up]")
        checks = check_map(md)
        self.assertFalse(checks["diagram_repair_loop"])
        self.assertTrue(checks["diagram_has_sandbox"])

    def test_repair_loop_without_exhaustion_exit_fails(self):
        # The cycle remains, but with no attempts-exhausted branch out of
        # the loop the bounded-retry flow is incomplete.
        md = self.md.replace("    V -->|Fail, attempts exhausted| DN([Done + report])\n", "")
        checks = check_map(md)
        self.assertFalse(checks["diagram_repair_loop"])
        self.assertTrue(checks["diagram_has_sandbox"])

    def test_repair_loop_plan_repairs_exit_alone_fails(self):
        # Regression: a plan-repairs diamond exit (verification-failure
        # path) must not credit execution exhaustion — in the code the
        # attempt loop returns failed directly at attempt == max_attempts.
        md = self.md.replace("    V -->|Fail, attempts exhausted| DN([Done + report])\n", "")
        md = md.replace("    V -->|Pass| AP[ApprovalGate]",
                        "    V -->|Fail| RQ{Plan repairs left?}\n"
                        "    RQ -->|yes| P[Plan as DAG]\n"
                        "    RQ -->|no| DN([Done + report])\n"
                        "    V -->|Pass| AP[ApprovalGate]")
        checks = check_map(md)
        self.assertFalse(checks["diagram_repair_loop"])

    def test_gate_without_fail_closed_exit_fails(self):
        md = self.md.replace("    DEC -->|reject or timeout| DN([Done + report])\n", "")
        checks = check_map(md)
        self.assertFalse(checks["diagram_gate_before_live"])

    def test_repair_loop_with_runtime_helper_label(self):
        # Regression: a runtime node listing `_run_sandbox` before the real
        # Sandbox node must not shadow it (first-match false negative).
        md = self.md.replace(
            "    G --> MO{{Mode? Ask Plan Execute}}",
            "    RT[runtime.py: _run_sandbox] --> G\n"
            "    G --> MO{{Mode? Ask Plan Execute}}")
        checks = check_map(md)
        self.assertTrue(checks["diagram_repair_loop"])

    def test_mode_branch_as_three_separate_nodes(self):
        # The mode decision drawn as three nodes branching from one
        # decision diamond also passes (the other form of the check).
        md = self.md.replace(
            "    G --> MO{{Mode? Ask Plan Execute}}\n    MO --> R[Research + Memory recall]",
            "    G --> MO{{Mode?}}\n"
            "    MO -->|Ask| A[Ask interview]\n"
            "    MO -->|Plan| P2[Plan]\n"
            "    MO -->|Execute| E2[Execute]\n"
            "    A --> R[Research + Memory recall]\n"
            "    P2 --> R\n"
            "    E2 --> R")
        checks = check_map(md)
        self.assertTrue(checks["diagram_mode_decision"])

    def test_short_prose_fails_prose_present(self):
        md = self.md.split("## How it works")[0] + "## How it works\n\nShort.\n"
        checks = check_map(md)
        self.assertFalse(checks["prose_present"])

    def test_prose_without_repair_limit_fails_prose_repair(self):
        md = self.md.replace(", at most 3 attempts,", ",")
        checks = check_map(md)
        self.assertFalse(checks["prose_repair_loop"])
        self.assertTrue(checks["prose_mode_decision"])


class RenderCheckTests(unittest.TestCase):
    def test_no_mermaid_block_renders_false(self):
        res = ARCHIE.mermaid_render_check("")
        self.assertFalse(res["ok"])

    def test_mmdc_missing_records_not_run(self):
        with patch("subprocess.run", side_effect=FileNotFoundError):
            res = ARCHIE.mermaid_render_check("flowchart TD\n    A --> B")
        self.assertIsNone(res["ok"])


class TemperatureTests(unittest.TestCase):
    def test_default_is_greedy_zero(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(ARCHIE._resolve_temperature(None), 0.0)

    def test_env_override(self):
        with patch.dict(os.environ, {"AIVA_ARCHIE_TEMP": "0.7"}):
            self.assertEqual(ARCHIE._resolve_temperature(None), 0.7)

    def test_explicit_value_wins_over_env(self):
        with patch.dict(os.environ, {"AIVA_ARCHIE_TEMP": "0.7"}):
            self.assertEqual(ARCHIE._resolve_temperature(1.0), 1.0)
            self.assertEqual(ARCHIE._resolve_temperature(0), 0.0)


class KnownGapTests(unittest.TestCase):
    def test_word_stuffed_blank_diagram_passes_content_checks(self):
        """A diagram with every required word in one node, and the prose
        requirements stuffed in a comment, still passes the content checks.

        The graph checks now catch the missing structure: there is no
        real mode branch (one node is not a branch) and no repair loop
        (no cycle back to the sandbox). The prose checks still cannot
        tell a comment from real prose. That is why the v3 protocol
        requires human review before a full score counts as a pass.
        """
        md = """# Architecture

## Diagram

```mermaid
flowchart TD
    A[GoalRunner DAG Sandbox verify_plan ApprovalGate Memory Learn Ask Plan Execute Repair] --> B[Live]
```

## How it works

<!-- goalrunner dag sandbox verify_plan approvalgate memory learn ask plan
execute repair 3 persist verify by code approval live mode interview -->
"""
        checks = check_map(md)
        self.assertEqual(len(checks), 18)
        # Content checks cannot see that this is stuffing, not a diagram.
        for name in ("diagram_has_goalrunner", "diagram_has_dag",
                     "diagram_has_sandbox", "diagram_has_verify_plan",
                     "diagram_has_approvalgate", "diagram_has_memory",
                     "diagram_has_learn",
                     "prose_mode_decision",
                     "prose_verify", "prose_repair_loop",
                     "prose_gate_before_live", "prose_learn"):
            self.assertTrue(checks[name], name)
        # The graph checks do catch the missing structure. The gate check
        # also fails here: ordering alone passes, but there is no
        # reject/timeout fail-closed branch — that part of the known gap
        # is closed by the fail-closed requirement.
        self.assertFalse(checks["diagram_mode_decision"])
        self.assertFalse(checks["diagram_repair_loop"])
        self.assertFalse(checks["diagram_gate_before_live"])
        self.assertFalse(checks["prose_present"])


if __name__ == "__main__":
    unittest.main()
