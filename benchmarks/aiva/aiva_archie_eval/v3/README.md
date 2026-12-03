# AIVA AI Agent Architecture Eval (AIVA-AAA-Eval)

This benchmark evaluates whether a model can reverse-engineer Aidon's
goal-execution architecture from a pinned source snapshot and explain it
as a Mermaid diagram plus technical prose. It is a distinct task from
the historical Archie HTML-explainer benchmarks.

v1 and v2 remain frozen under `../v1/` and `../v2/`. Their prompts,
runners, and results are historical artifacts. Do not rename or rewrite
their results, and do not compare their scores directly with
AIVA-AAA-Eval: the tasks, evidence, and scoring differ.

## Scope

Current milestone: **M1, ARCHITECTURE.md**. The model receives a pinned
Aidon snapshot containing the README, source-tree layout, and signatures
of flow-critical files. It must infer the real architecture rather than
restate an answer supplied in the prompt.

Future milestones may extend the same evidence-based evaluation to a
README, an arXiv-style paper, an HTML explainer, or customer slides.
Those are not implemented by this M1 runner and must not be described
as completed capabilities.

ASI is out of scope. This evaluation covers Aidon only.

## Protocol

- **Pinned source:** `snapshot/`, Aidon commit
  `5ecbbdec4765f4775032c3decb111ad6cf5ea4c3` (2026-11-04). The runner
  reads this snapshot, not the live repository. Updating the snapshot
  requires a new version of the evaluation.
- **Context:** use the documented 128K server context and q4 KV cache
  configuration when comparing models on the target deployment. Record
  any deviation in run metadata.
- **Sampling screen:** each model receives one run at temperature
  `0`, `0.7`, and `1.0`; `top_p=1.0`, `top_k=0`, `min_p=0`
  where supported. Reasoning budget defaults to 4096. Select the
  temperature with the highest automated score; ties go to the lower
  temperature. These are screening runs, not repeat measurements.
- **Repeatability:** after selecting the winning temperature, perform
  three additional runs at that setting. Keep every screening and repeat
  artifact. Never cherry-pick a single attractive output.
- **Scoring:** static checks are a coarse diagnostic only. Mermaid
  rendering is checked with `mmdc` when installed; a missing renderer is
  recorded as not run, not as a pass. Automated presence checks do not
  establish semantic correctness.
- **Human review:** required for a benchmark pass. Review the diagram
  and prose against [rubric.md](rubric.md), record reviewer, date,
  evidence, category scores, mean, and verdict in the run's
  `visual_judge` field. Automated and human scores remain separate.

The runner accepts environment overrides for sampling:
`AIVA_ARCHIE_TEMP`, `AIVA_ARCHIE_TOP_P`, `AIVA_ARCHIE_TOP_K`,
and `AIVA_ARCHIE_MIN_P`. The scripted screen uses explicit
temperatures and writes a distinct artifact directory for each run.

## Running

From the scorecard repository root:

```bash
python benchmarks/aiva/aiva_archie_eval/v3/archie_eval.py \
  --base-url http://localhost:8080/v1 --model <model-alias> \
  --label <model-label> \
  --output benchmarks/aiva/aiva_archie_eval/v3/results/<model-label>
```

The default protocol performs the three-temperature screen followed by
three repeats at the winning temperature. Use `--single-run` only for
debugging; do not include such runs in comparative results.

## Results

Per-model results live in [RESULTS.md](RESULTS.md). Each run has its own
directory with `ARCHITECTURE.md`, `generation.json`, checks, and
metadata. The summary records the screening scores, selected
temperature, and repeat runs. A result without a completed human review
is provisional, regardless of its automated score.
