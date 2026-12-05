# AIVA-AAA-V3 — AIVA AI Agent Architecture eval (code → documents)

AAA = AI Agent Architecture. v3 is the code → documents eval: the model
reads the pinned Aidon snapshot and grows it into five documents, one
per milestone. It is a different eval from Archie v1/v2 (the HTML
explainer of the AIVA runtime) — different subject, different skill —
so its scores must not be compared directly with v1 or v2.

v1 and v2 are frozen under `../v1/` and `../v2/` (runners, prompts,
results, `RESULTS.md`). Do not mix v1, v2, and v3 scores: different
tasks, different sampling, different context.

## Milestones

Each milestone is a document the model must generate from the same
pinned Aidon snapshot (`snapshot/`, Aidon commit `5ecbbdec`,
2026-11-04: README, TREE, STRUCTURE — signatures of the 24
flow-critical files, no bodies). No gating between milestones: every
model runs all of M1–M5 and is scored on each separately.

| Milestone | Document | Runner | Checks | Rubric | Results |
|---|---|---|---|---:|---|
| M1: ARCHITECTURE.md | Mermaid flowchart + prose | [`m1/archie_eval.py`](m1/archie_eval.py) | 18 (12 diagram + 6 prose) | [`m1/rubric.md`](m1/rubric.md) | `results/<model>/m1/` |
| M2: README.md | user/developer README | [`m2/readme_eval.py`](m2/readme_eval.py) | 14 | [`m2/rubric.md`](m2/rubric.md) | `results/<model>/m2/` |
| M3: PAPER.md | arXiv-style paper | [`m3/paper_eval.py`](m3/paper_eval.py) | 15 | [`m3/rubric.md`](m3/rubric.md) | `results/<model>/m3/` |
| M4: EXPLAINER.html | Archie HTML explainer (dark glowing theme, working Play/Pause/Restart/Step) | [`m4/explainer_eval.py`](m4/explainer_eval.py) | 18 | [`m4/rubric.md`](m4/rubric.md) | `results/<model>/m4/` |
| M5: SLIDES.html | sales slides ("one goal — it does the rest") | [`m5/slides_eval.py`](m5/slides_eval.py) | 14 | [`m5/rubric.md`](m5/rubric.md) | `results/<model>/m5/` |

Detail per milestone lives in its folder (`m1/`–`m5/` each have
`README.md`, `prompt.md`, `rubric.md`).

## Shared protocol

- **Server ctx 128K with q4 KV cache** (`--ctx 131072 --kv q4`) — the
  default for every v3 run. The snapshot itself is only ~10k tokens, so
  128K leaves ample generation room (runners default `--max-tokens
  32768`). Quality caveat: q4 KV costs some quality, keys more
  sensitive than values — if agentic reasoning suffers, first try q8
  for K and q4 for V before dropping context.
- **Sampling pre-search per model**: one run each at temp {0, 0.7, 1.0}
  (top_p 1.0, top_k 0, min_p 0), reasoning budget 4096
  (`thinking_budget` on RustingStrata). Pick the best score; ties go to
  the lower temp. The winning sampling is the model's optimum temp; the
  Web-Game retest for that model runs at it.
- **Runs at the winning sampling**: record all runs, no cherry-picking.
- Runner honors env overrides: `AIVA_ARCHIE_TEMP`,
  `AIVA_ARCHIE_TOP_P`, `AIVA_ARCHIE_TOP_K`, `AIVA_ARCHIE_MIN_P`.
- Fresh `results/<model>/m1|m2|m3|m4|m5/<label>/` per run;
  rejected/failed-model runs go to `reject/` (kept forever, never
  bulk-deleted).

Run one milestone from the scorecard repo root on dev, e.g. M1:

```sh
python benchmarks/aiva/aiva_archie_eval/v3/m1/archie_eval.py \
  --base-url <openai-compatible /v1> --model <alias> \
  --output benchmarks/aiva/aiva_archie_eval/v3/results/<model>/m1 \
  --label <label> --backend rustingstrata --reasoning-budget 4096 \
  --single-run
```

## Models run so far

| Model | Archie optimum temp | Notes |
|---|---|---|
| `qwen4` | 0.0 (M1 screen pick) | full sweep t0/t07/t10 + opt |
| `qwen4-uncensored` | 0.7 | full sweep t0/t07/t10 + opt |
| `agents-a1-apex` | 0.0 | full sweep t0/t07/t10 + opt |
| `occamy-1.0-apex` (alias `occamy-apex`) | 0.0 | full sweep t0/t07/t10 + opt |
| `occamy-ornith` | 0.7 | known-temp single run |
| `cyber-tiel` | 0.0 | known-temp single run |
| `caveling-gsq` | 0.7 | known-temp single run |
| `inkling-gsq-iq3s` | 0.0 | known-temp single run |
| `swift` | 0.0 | known-temp single run |
| `agents-a1` | 0.7 | known-temp single run |

ASI is out of scope for v3 (his call 2026-12-03). Only Aidon.

## Human review (required)

Automated checks are diagram-parse and presence checks; a high score
has been vacuous emptiness before. A full score without a recorded
human review is an unreviewed score, not a pass. Review each saved
artifact against its milestone rubric and fill `visual_judge` in
`<label>.checks.json` (the runner writes it as `null` until a real
review is performed). See the shared [preliminary screen
review](../aiva_screen_human_review.md) for how Archie and Web-Game
together form the screen.

## Results

Prior scores (16K-ctx full run + partial qwen4 128K sweep) are archived in
[archive/RESULTS.md](archive/RESULTS.md) with run artifacts in
`archive/results/` — kept for reference until the deletion call. New runs
write fresh `results/<model>/mN/<label>/` folders; the combined table will
be rebuilt as `RESULTS.md` once reruns land. Detailed per-run tables live in
each result folder
(`<label>.checks.json`, `<label>.meta.json`).

> Context note (2026-12-05): the recorded rows were served at **16K
> server ctx** (model presets), not the 128K/q4 default. A rerun at
> 128K/q4 is queued; once it lands we decide whether the 16K rows stay
> or are discarded. Do not compare 16K rows against 128K rows.
