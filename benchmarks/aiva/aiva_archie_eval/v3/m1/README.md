# AIVA-AAA-V3 — Milestone 1: ARCHITECTURE.md (Mermaid-from-code)

AAA = AI Agent Architecture. Milestone 1 of the v3 architecture eval: the
model reads the pinned Aidon snapshot and writes ARCHITECTURE.md (a Mermaid
flowchart + prose). It is a different eval from Archie v1/v2 (the HTML
explainer of the AIVA runtime) — different subject, different skill — so
its scores must not be compared directly with v1/v2.

v1 and v2 are frozen under `../../v1/` and `../../v2/` (runners, prompts,
results, `RESULTS.md`). Do not mix v1, v2, and v3 scores: different
tasks, different sampling, different context.

v3 is a different skill from v1/v2. v1/v2 hand the model the pipeline
on a plate and ask for the HTML explainer; v3 makes the model figure
out the architecture from the code itself. A model that could not make
a working v1 explainer is not retested on v3 — see "Which models run v3"
below.

## Milestones — the documents v3 grows into

v3 is the code → documents eval. Each milestone is a document the model
must generate from the same pinned Aidon snapshot:

- **M1: ARCHITECTURE.md** — Mermaid diagram + text description of the
  architecture. Implemented in this PR (prompt, runner, 18 checks,
  rubric). The Mermaid diagram is the visual part of M1, not the whole
  of it.
- **M2: README.md** — implemented (prompt, runner, 14 checks,
  rubric).
- **M3: arXiv-style paper** — implemented (prompt, runner, 15 checks,
  rubric).
- **M4: Archie HTML explainer** — implemented (prompt, runner, 18
  checks, rubric). Same task as the v2 HTML
  explainer, new style: dark theme, glowing boxes, icon-driven,
  color-coded, dark palette of mint, rose, and dark green, title on
  top, centred, animated packets/dots with working Play / Pause /
  Restart / Step controls and a stage indicator. Style described in
  words only in the prompt — no person name, no image reference.
- **M5: Slides for potential customers** — implemented (prompt, runner,
  14 checks, rubric). Same M4 theme,
  professional looking, leading with Aidon's main sell point: it is not
  a chatbot that answers questions — it takes one goal and does the
  rest (researches, plans as a DAG, builds its own tools when it lacks
  one, verifies in a sandbox, gets human approval before anything goes
  live, executes, and learns). Tagline: "You give it one goal — it does
  the rest."

No gating between milestones: every model runs all of M1–M5 and is
scored on each separately. A blank M1 diagram is a fail for M1 — the
model still runs M2–M5.

ASI is out of scope for v3 (his call 2026-12-03). Only Aidon.

## v3 protocol (M1, current)

- **Pinned source**: `../snapshot/` (PR #25) — Aidon at commit `5ecbbdec`
  (2026-11-04): README, TREE, STRUCTURE (signatures of the 24
  flow-critical files, no bodies). The runner reads the snapshot, never
  the live repo. To update it, re-pin and version the eval (v3 → v4).
- **Server ctx 128K with q4 KV cache** (`--cache-type-k q4_0
  --cache-type-v q4_0`) — the production setting for an 8B in ~11 GB
  (~4.9 GB Q4 weights + ~4.8 GB q4 KV ≈ 9.7 GB), so the eval measures
  the real setup. Quality caveat: q4 KV costs some quality, keys more
  sensitive than values — if agentic reasoning suffers, first try q8
  for K and q4 for V before dropping context. The snapshot itself is
  only ~10k tokens, so 128K leaves ample generation room.
- **Sampling pre-search per model**: one run each at temp {0, 0.7, 1.0}
  (top_p 1.0, top_k 0, min_p 0), reasoning budget 4096. Pick the best
  score; ties go to the lower temp (deterministic > sampled). This sweep
  is by design — different models work best at different temps; the eval
  compares overall performance/potential, not performance at one fixed
  temperature. The winning sampling is the model's optimum temp; the
  Web-Game retest for that model runs at it (see the [Web-Game v2
  protocol](../../../aiva_webgame_eval/v2/README.md)).
- **Three runs at the winning sampling**: record all three results, no
  cherry-picking. (Repeat measurement at the pre-search winner — not a
  locked-temp protocol; the sweep above is the design.)
- **Reasoning budget 4096**, `thinking_budget` on RustingStrata.
- Runner honors env overrides (defaults = old v1 behavior):
  `AIVA_ARCHIE_TEMP`, `AIVA_ARCHIE_TOP_P`, `AIVA_ARCHIE_TOP_K`,
  `AIVA_ARCHIE_MIN_P`.
- **18 automated checks** (12 diagram + 6 prose) — see
  `archie_eval.py::static_checks`. The Mermaid render check uses `mmdc`
  (mermaid-cli) when installed, passing a Puppeteer `--no-sandbox`
  config (a bare `mmdc` cannot launch Chromium in this environment);
  when `mmdc` is absent the check is recorded as not-run (`ok: null`),
  never as a pass.
- Fresh `../results/m1/<label>/` per run; rejected/failed-model runs go to
  `reject/` (kept forever, never bulk-deleted).

## How to run it

From the scorecard repo root on dev:

```sh
python benchmarks/aiva/aiva_archie_eval/v3/m1/archie_eval.py \
  --base-url <openai-compatible /v1> --model <alias> \
  --output benchmarks/aiva/aiva_archie_eval/v3/results/m1 \
  --label <label>
```

Same sampling/backend flags as M2–M5 (`--backend rustingstrata`,
`--reasoning-budget 4096`, `AIVA_ARCHIE_TEMP` override). See
`../README.md` for the full v3 protocol covering all milestones.

## Which models run v3

Run v3 only on models that passed the v1/v2 screen — on the v2 scores
collected so far that is **inkling-2-mini** and **Swift** (the only two
that passed both Archie and Web-Game). **agents-a1** gets one run to
find out (near the bar on Archie, weak on Web-Game logic). Models
rejected on v1/v2 are not retested on v3: v3 is harder in the way that
matters (code comprehension, not just HTML generation), and the
predictor is Web-Game, which tests whether a model understands a system
well enough to make it work.

## Human review (required)

The automated diagram checks parse the Mermaid block into a graph and
validate nodes, edges, and cycles — the repair loop must be a real cycle
back to the sandbox, not just the words "repair" and "sandbox" in the
diagram. The prose checks are presence checks, and a high score has been
vacuous emptiness before. An 18/18 without a recorded human review is
an unreviewed score, not a pass. Review the saved `ARCHITECTURE.md`
and its rendered diagram against [RUBRIC.md](RUBRIC.md), then fill
`visual_judge` in `<label>.checks.json` (the runner writes it as
`null` until a real review is performed). See the shared
[preliminary screen review](../../../AIVA_SCREEN_HUMAN_REVIEW.md) for how
Archie and Web-Game together form the screen.

## Results

Per-model results live in [../RESULTS.md](../RESULTS.md) — that file is the
single source of truth; do not duplicate its table here. Detailed per-run
tables live in each result folder (`<label>.checks.json`,
`<label>.meta.json`).
