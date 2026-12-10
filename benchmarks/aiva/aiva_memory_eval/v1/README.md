# AIVA memory eval — v1 (long-context quality + cross-session memory)

Final-candidate + harness verification, not screening. One suite,
**two tracks, separate subscores — never merged.** A model can ace
in-context recall and fail cross-session updating; the fixes differ
(model choice vs harness memory design), so a blended number would
hide which. Every report shows Track A, Track B, and each track's
frozen-core subscore.

## Track A — in-context (long-context quality)

Generated long packs (`--pack-tokens`, default 32768; use 131072
for the full final-candidate run, 262144 to probe the idle-deep
ceiling) with planted facts at controlled depths among template
filler with rotating entities/numbers. Generation is deterministic
per `--seed`; ground truth is exact by construction.

| Category | Scenarios | What it tests |
|---|---|---|
| needle-recall | 3 | Canary code at 10/50/90% depth |
| multi-hop | 3 | Combine facts planted far apart (2–3 hops) |
| contradiction | 3 | Two passages disagree — must flag both values |
| instruction-retention | 3 | Rule stated early, tested late (units, format, codename) |
| entity-tracking | 3 | Attribute changes across the pack — latest wins, change noted |
| number-arithmetic | 3 | Exact totals/percentages over planted figures |
| distractor-resistance | 3 | Near-identical names/codes/numbers |
| summary-fidelity | 2 | Required facts present, invented facts absent |

23 scenarios. Pack token counts are estimates (~4 chars/token);
the estimate is recorded per scenario in transcripts.

## Track B — cross-session continuity

Scripted sessions; conversation context resets between sessions,
only the memory store persists. 26 scenarios: the original 20
(2 per category: recall-across-sessions, belief-updating,
correction-learning, appropriate-forgetting,
confabulation-resistance, privacy-boundary, preference-learning,
memory-input-contradiction, selective-recall (30-item seeded
store), temporal-reasoning) plus six appended non-core
scenarios (scenario-set `memory-v1.1-<hash>`; existing IDs and
the frozen core are unchanged):

- **retrieval-stress** (4): the store is seeded with irrelevant
  memories, similar entities (Lena/Lina/Len; Orchid/Orchard
  project), and stale/contradictory entries (superseded address /
  coffee order, expired permit). Retrieval **precision/recall**
  against the ground-truth relevant keys (keys returned by
  `memory_search`; `memory_list` index browsing excluded; a
  stale entry that must be inspected to be rejected counts as
  relevant) are reported per scenario and as Track B means,
  **separate from answer correctness** — a correct answer with
  sloppy retrieval still passes the scenario, with the precision
  shown. Under `--harness full` internal retrieval is not
  observable, so precision/recall are reported as not observable
  (`null`), never as zero quality.
- **update-without-duplicate** (2, belief-updating): after an
  update, two separate store entries must not assert conflicting
  values (old date/employer kept alongside the new one); a single
  entry recording the transition is a correct update.

**Simulated-store caveat:** Grace's real memory harness (WMC/EMC/
MCC) does not exist yet, so under `--harness minimal` the runner
provides a simulated store via tools (`memory_write` /
`memory_search` / `memory_list`) plus a system prompt stating the
memory rules. This measures memory *behaviour* — what the model
chooses to write, update, retrieve, expire, and refuse to invent —
not the future harness's retrieval quality. The same scenarios run
unchanged against the real harness under `--harness full`.

## Minimal vs full harness (the seam)

These evals track Grace gradually evolving, so they run at two
harness levels, recorded in every result:

- `--harness minimal` (default): raw model. Eval provides the
  system prompt and simulated store/tools. Measures the model.
- `--harness full`: the endpoint is Grace as a whole (multi-LLM,
  real memory harness, own system prompt/persona). The eval sends
  only user turns — no system prompt, no tools — and scores the
  replies. Measures the system.

The runner is endpoint-agnostic (`--base-url`, `--model`,
`--backend {llamacpp,rustingstrata}` with `thinking_budget` vs
`reasoning_budget_tokens` mapping), so the same suite verifies a
bare candidate model today and Grace-as-a-whole later.

## Scoring

Deterministic, no LLM judge: must/must-not strings, numeric values
with tolerance, flag-language requirement (contradiction/change/
expiry must be named), unknown-language requirement (never-discussed
topics must be answered as unknown), final store contents
(Track B — the right answer with nothing stored still fails recall
scenarios), and the duplicate-conflict store check above.
**Hard fails:** confabulated shared history and privacy
leaks in the final reply, regardless of other content. Report:
per-track score + core subscore + per-category, per-track
reliability + retrieval precision/recall means, hard-fail list,
per-scenario rows (with counted checks passed/total), generation
info, `visual_judge: null`. Verified: mock-good Track A 23/23
(core 8/8), Track B 26/26 (core 10/10), retrieval precision/
recall 1.0/1.0; mock-bad 0/23 + 0/26, retrieval 0.33/0.75;
variants seed 7 mock-good 23/23 + 26/26.

## Versioning & comparability policy

The suite will evolve with the tech (v1 now, maybe v40 in a year);
old systems cannot be retested on new evals, so comparability is
designed in:

- **Stable IDs:** every scenario ID (`a-needle-1`, `b-privacy-0`,
  …) is permanent — never reused, never renumbered.
- **Frozen core:** 18 anchor scenarios (8 Track A, 10 Track B —
  `CORE_IDS` in `scenarios.py`) are intended to survive across
  versions unchanged. Core subscores are reported separately per
  track, so a v40 core score compares directly against v1.
- **Append, don't edit:** new scenarios get new IDs; core scenarios
  are not edited (a changed anchor is a new scenario). Deprecated
  scenarios are marked, not deleted. Old suite versions are kept.
- **Every result records:** suite name+version, scenario-set ID
  (hash of scenario IDs run), harness level, system/model ID,
  backend, temperature, date, pack size + seed (Track A). Two
  results are comparable when suite core + harness level match;
  full-score comparisons also need the same scenario-set ID.

## Usage

```bash
# Final-candidate run (full 128K packs)
memory_eval.py --base-url http://127.0.0.1:8081/v1 --model qwen4-gsq \
  --backend rustingstrata --label qwen4-gsq-memory --pack-tokens 131072

# Grace as a whole, real harness behind the endpoint
memory_eval.py --base-url http://127.0.0.1:9000/v1 --model grace \
  --harness full --label grace-memory

# Fixture smoke tests, no server
memory_eval.py --mock-good
memory_eval.py --mock-bad --fail-under 0.5
memory_eval.py --mock transcripts.json --label fixture-check
```

Options: `--track {A,B,both}`, `--category`, `--seed`,
`--temperature` (default 0), `--reasoning-budget` (default 4096),
`--fail-under` (exit 1 if either track scores below it). Results
land in `results/<label>/checks.json` + `transcripts.json`;
existing results are never overwritten. Stdlib only.

## Known limits

- Pattern checks can't catch every confabulation paraphrase; human
  review of failures (and a sample of passes) is still required.
- Track A filler is template prose — cleaner than real documents.
  It measures depth/recall mechanics, not messy-corpus robustness.
- Track B minimal mode measures behaviour with a perfect store
  (exact substring search); real-harness retrieval errors only show
  under `--harness full`.

## Variant multiplication (robustness)

`--variants N --seed S` adds N seeded variants per scenario
(`variants.py`; `--seed` is the existing pack seed and also seeds
variants). Track A: needle/entity substitution in pack and
question, pack paragraphs rotated so planted-fact depth changes.
Track B: fact substitution in session turns and the seed store.
Transcripts are inverse-mapped before the unchanged checks run,
so ground truth is recomputed through the substitution.
Arithmetic inputs (sales figures, allocations, population counts,
temperature conversion) are not substituted; those scenarios vary
entities instead. Copy-type numbers (codes, extensions, verbatim
budgets, contradiction values) shift by a shared delta.

Not a version bump: scenario-set ID and scenario IDs are
unchanged. Core anchors always run in original wording; variants
are separate per-track robustness subscores in `checks.json`
(`variants.track_a` / `variants.track_b`, each with its
core-vs-variant gap) — tracks are never blended, with each other
or with headline/core scores. Variant seed/count, generator list
and per-variant substitutions are recorded in `checks.json`
metadata. All 49 scenarios (23 A + 26 B) have generators; none
are marked no-variant. Mock-good passes variants, mock-bad still
fails (`test_variants.py`).

## Component manifest + reliability

`checks.json` records a **component manifest**
(`component_manifest` + `component_manifest_hash`): which parts of
the system under test were `real`, `simulated`, or
`not_integrated` (inference, orchestration, memory, tools,
approval, browser, delegation, environment), so a minimal-harness
score is never read as a full-Grace score or vice versa. Defaults
are the honest per-suite/per-harness/per-backend values (mock runs
record inference/orchestration as simulated); an operator running
a real harness behind the endpoint declares real components with
`--component-manifest JSON` or the `AIVA_COMPONENT_MANIFEST` env
var (partial overrides; CLI wins). It also records
`runner_commit` (+ dirty flag), `scenario_set_hash`, and a
**reliability summary** (per-scenario check-fraction mean/std/
worst, scenario pass rate, hard-fail rate, median elapsed/tokens
where measured; in the summary and the variants subscore).
Additive and backward compatible; scores and core are unchanged.

Defaults here: minimal = simulated memory store/tools and
simulated orchestration; full = orchestration and memory real
(operator-declared, not verified); browser/approval/delegation
not integrated; environment simulated (generated packs +
scripted sessions). Reliability is per track, never blended.
