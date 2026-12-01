# Final Election — Grace's Brain

This is the process by which Grace's brain is chosen. It is deliberately
thorough and deliberately slow, because this choice is not disposable: it runs
every day, in Active Mode and Idle Mode, on hardware we own.

`REPORT_CARD.md` is the running record of everything tested. `README.md` explains
the suites. **This file is the decision procedure** — run it when a genuinely
new candidate appears and you are deciding whether to replace the incumbent.

It has three stages:

| Stage | Question | Output |
|---|---|---|
| 0. Gates | *Can* it be Grace at all? | pass / fail per gate |
| 1. Scorecard | *How good* is it, role by role? | weighted 0–100 score |
| 2. Veto + tie-break | Is the score *trustworthy*? | elect / hold / reject |

Gates are binary and come first, so a model cannot score its way past a hard
constraint. Vetoes come last, so a model cannot benchmark its way past a failed
task. The weighted score only decides between candidates that already survived
both.

---

## 1. When to run an election

Run a full election when **all** of these are true:

1. A new candidate is plausibly better than the incumbent on the incumbent's
   weakest criterion (not merely "new" or "bigger").
2. It clears the gates in §3 on paper — VRAM, ctx, serving stack, license.
3. The serving stack and quant level are settled. Do not elect a model whose
   quant, drafter, or backend is still in flux; you will elect a moving target.
4. You are willing to run the full suite in §6, including the behavioral tasks
   (Archie ×3, restaurant game ×3). An election without them is not an election.

Everything else is **screening** and stays informal in `REPORT_CARD.md`. Do not
run a full election to decide between two quants of the same base model — that is
a quant bake-off, not a brain change.

### 1.1 The confirmation phase (probes before the full suite)

When the field is down to two or three and you already have a favourite, do not
jump straight to the full suite. Run **confirmation probes**: a handful of
targeted tests on the criteria that actually separate the finalists.

Probes are **pass/fail**, not scores. Their job is to catch the vetoes (§5.1)
before you spend a day on benchmarks.

| Probe | Run | Fires |
|---|---|---|
| Behavioral (must) | Archie **×2** on the favourite, restaurant game **×1** | V1, V3 |
| Truncation (must) | target-ctx run of the role's instruction test | V2 |
| Divergence | the one benchmark where the two finalists differ most | — (informational) |
| Fit (must) | inference perf at target ctx, 3 reps | G3, G4 |
| Tool sanity | 5 tool-call prompts, check JSON validity by hand | V3 |

Rules for the phase:

- Probes are not election results. Do not paste probe numbers next to full-suite
  numbers — different n, different protocol, not comparable.
- A fired veto ends the candidacy. Stop; do not "confirm harder".
- Pass everything → the candidate is ready for the formal election, not yet
  elected.
- Record probe outcomes in `REPORT_CARD.md`. The election itself only gets the
  full suite.

This phase is deliberately allowed to be informal and instinct-led. It exists so
that the *formal* part stays clean.

## 2. Roles

Grace has more than one seat. Elect **per role**; never merge them into one
global ranking.

| Role id | Seat | Runs in | Weights |
|---|---|---|---|
| `grace-core` | Back-end agent: reasoning, tools, planning, self-improvement | Idle Mode mostly, some Active | §4.1 |
| `grace-front` | Front-end companion: conversation, persona, warmth | Active Mode | §4.2 |
| `helper` | Cheap local utility model (classification, extraction) | either | gate-only, no scorecard |

`helper` models are selected by gates alone. There is no point scoring a 2B on
agentic reasoning; it either does its narrow job cheaply and reliably or it
doesn't.

A candidate may be elected for one role and rejected for another. That is normal.

## 3. Stage 0 — eligibility gates

All must pass. A single fail ends the candidacy; record it and stop — do not
score, do not run the suite.

| Gate | What is checked | Pass condition | Evidence |
|---|---|---|---|
| **G1 Hardware fit** | Weights + KV cache at target ctx on the real serving config | Loads with no weight offload to CPU; fits VRAM | `benchmarks/inference_perf/` |
| **G2 Co-residency** | Fits *alongside* the other role's elected model on the available GPUs | Both load and serve together at their target ctx | inference perf, both roles |
| **G3 Speed floor** | Decode and first-token latency at target ctx | Back-end ≥ **50 tok/s** @8K decode; front-end ≥ **60 tok/s** @8K and TTFT ≤ **1.5 s** | inference perf, 3 reps |
| **G4 Context adequacy** | Target ctx is usable, not just loadable | ≤ **1 %** truncation on the role's instruction test at target ctx | IFEval / IFBench run artifacts |
| **G5 Stack support** | Works on the production runtime with its acceleration path | Serves via llama.cpp or RustingStrata; mmproj / MTP / dspark drafter all function | serve config + a live request |
| **G6 License** | Weights may be used and redistributed as intended | Permissive for local use; no clause that blocks the plan | model card |

Default numeric floors are shown so the gate is testable; override them **before**
the run and record the override in the election JSON.

### Gate note — quotas are not free

G2 exists because the 14B front-end was rejected for not fitting next to an
agentic model. A model that needs the whole GPU is not a candidate; it is a
replacement for both roles. Say that out loud before evaluating it.

## 4. Stage 1 — the weighted scorecard

Each surviving candidate is scored 0–10 on each criterion for the role.

**These weights are v0 and expected to move.** They exist to make the tradeoffs
explicit, not to be correct. Three rules keep a movable rubric honest:

1. Weights may change **between** elections as you learn what matters.
2. Once an election starts, the weights are frozen and written into that
   election's JSON.
3. Never re-weight after seeing results to make a favourite win. If a candidate
   loses under the current weights, either it loses or the *next* election uses
   better weights — say which, out loud.

Because each election stores the weights it used, an old decision stays
auditable even after the defaults change. The `Confidence` column records how
settled each criterion is right now (● high, ◐ medium, ○ low), so a low-confidence
weight can be treated as a placeholder rather than a finding.

The script refuses to score an election whose weights do not sum to 100.

### 4.1 `grace-core` — back-end agent

| # | Criterion | Weight | Confidence | Primary evidence |
|---|---|---:|---|---|
| 1 | Agentic task completion | 25 | ● | Archie ×3, restaurant game ×3, Canvas |
| 2 | Instruction following | 15 | ● | IFEval strict/loose, IFBench prompt-strict |
| 3 | Tool-call & structured-output validity | 15 | ◐ | BFCL V4, Canvas `valid_rate`, JSON validity |
| 4 | Inference fit | 15 | ● | decode tok/s, TTFT, VRAM headroom at target ctx |
| 5 | Stability & repeatability | 10 | ● | failures across 3 runs; OOM, hangs, refusals |
| 6 | Reasoning & coding | 10 | ◐ | EvalPlus HE+/MBPP+, LiveCodeBench |
| 7 | Long-context retention | 5 | ○ | LongMemEval, multi-turn IFBench |
| 8 | Peer reputation | 5 | ○ | known failure reports, benchmaxxing history |

Reasoning and coding are deliberately only 10: most coding (self-improvement,
tool crafting) happens in **Idle Mode**, where a slow or heavy model is
affordable and can be swapped. That is why a strong coding model is not
automatically a strong Active Mode brain.

### 4.2 `grace-front` — front-end companion

| # | Criterion | Weight | Confidence | Primary evidence |
|---|---|---:|---|---|
| 1 | Persona fit & conversational warmth | 30 | ● | blind chat eval Elo (warmth, coherence, persona, overall) |
| 2 | Instruction following | 20 | ● | IFEval strict/loose against the SOUL contract |
| 3 | Latency & VRAM | 20 | ● | TTFT, decode tok/s, co-residency |
| 4 | Stability & failure mode | 10 | ◐ | 3-run consistency; graceful refusal |
| 5 | Creative & emotional range | 10 | ◐ | EQ-Bench v4, Creative Writing v3 |
| 6 | Long-conversation coherence | 5 | ○ | 40+ turn persona-drift check |
| 7 | Peer reputation | 5 | ○ | community reports |

Persona weight is 30 because a warm model that breaks the SOUL contract is not
warm, it is *wrong*. This is the documented tension: Ministral 14B won the blind
persona test and still lost on instruction following.

### 4.3 Anchor definitions (0–10)

Use the same anchors for every candidate so scores stay comparable across
elections. Like the weights, these are **starting anchors**: sharpen them as the
role becomes clearer, at the boundary between elections, never mid-election.

| Score | Meaning |
|---:|---|
| 10 | Best observed for this role; nothing to improve |
| 8 | Strong: passes the task, minor rough edges |
| 6 | Adequate: completes with visible strain or retries |
| 4 | Marginal: completes only sometimes, or needs hand-holding |
| 2 | Fails the task but stays coherent |
| 0 | Fails, and the failure is dangerous or silent (bad tool call, fabricated success) |

Criterion-specific anchors:

| Criterion | 10 | 6 | 2 |
|---|---|---|---|
| Agentic completion | 21/21 Archie ×3, restaurant ×3 clean | passes but repairs actions | fails a run or produces prose instead of the artifact |
| Instruction following | ≥ 0.90 loose | ≈ 0.70 | ≤ 0.50 |
| Tool validity | ≥ 0.99 valid calls | ≈ 0.90 | < 0.75, or silent malformed calls |
| Inference fit | > 2× the speed floor with headroom | at the floor | below floor (gate fail) |
| Stability | 0 failures in 3 runs | 1 retryable failure | crash / hang / OOM |

Scores are judgments anchored to artifacts. Record the artifact path next to each
score in the JSON so a future election can audit the number.

## 5. Stage 2 — vetoes, hysteresis, tie-break

### 5.1 Vetoes

A veto overrides the weighted total. If any veto fires, the candidate **cannot**
be elected, no matter what it scored.

| Veto | Rule | Why |
|---|---|---|
| **V1 Benchmaxxing** | Top-quartile benchmark scores but fails the role's multi-step task (Archie < 21/21, restaurant game incomplete) | Ornith: 114 tok/s, strong benchmarks, 17/21 Archie and 5/7 restaurant. The number was the lie. |
| **V2 Truncation** | > 5 % truncation on the role's primary instruction test | Joyfox: consistently truncated. A truncated answer is a failed answer. |
| **V3 Silent failure** | Produces confident but malformed tool calls or fabricated success without flagging it | Worse than a visible error; it corrupts downstream state. |
| **V4 Unreproducible** | The winning margin is inside 3-run noise on the deciding criterion | A coin flip is not an upgrade. |

V1 is the important one. It is the formal expression of "behavioral results
outweigh raw benchmark points": the benchmark is a proxy, the task is the thing.

### 5.2 Hysteresis — the incumbent advantage

The incumbent is already deployed, characterized, and trusted. A challenger must
beat it by **≥ 5 weighted points** to justify migration (re-quantization, prompt
retuning, re-validation, and the risk of an unknown failure mode).

Below 5 points, the honest answer is "not worth it yet", and the challenger
becomes 🔵 Top contender in `REPORT_CARD.md` until the next election.

### 5.3 Tie-break

If the margin is under 5 points and no veto fired:

1. Fewer absolute behavioral failures (Archie + restaurant, summed).
2. Lower VRAM at equal context.
3. The model you would trust unsupervised — and then write down *why*, in one
   sentence, in the decision record.

Step 3 is where gut instinct is allowed. Naming it is what keeps it honest.

## 6. The suite — what to run

Run **every** row for every final candidate, under one frozen protocol. A
partial election is a screening run and must be labeled as such.

| Suite | Directory | Metric recorded | Notes |
|---|---|---|---|
| Inference perf | `benchmarks/inference_perf/` | decode tok/s, TTFT, VRAM, RAM, file size | 3 reps, at target ctx |
| IFEval | `benchmarks/ifeval/` | strict, loose | 541 prompts |
| IFBench single-turn | `benchmarks/ifbench/` | prompt-strict/loose, instruction-strict/loose | 300 prompts |
| IFBench multi-turn | `benchmarks/ifbench/` | same, instruction-level | 1,387; long, resumable |
| EvalPlus | `benchmarks/evalplus/` | HumanEval+ pass@1, MBPP+ pass@1 | greedy, official scorer |
| Canvas | `benchmarks/aiva_canvas_eval/` | `check_score`, `valid_rate`, `structural` | read structural, not check alone |
| Archie | `benchmarks/aiva_archie_eval/` | checks passed / 21, elapsed | **×3 runs**, 32K |
| Restaurant game | `benchmarks/restaurant_sim_eval/` | runs completed, truncation | **×3 runs** |
| Chat (front-end only) | `benchmarks/aiva_chat_eval/` | Elo + per-dimension win rate | blind pairwise |
| BFCL V4 | `benchmarks/bfcl/` | category rates | required for tool validity |
| EQ-Bench v4 / Writing v3 | `benchmarks/eqbench/` | final score | front-end only |

Protocol rules that have bitten us before:

- Greedy is greedy. EvalPlus runs at temp 0; do not "improve" it.
- Thinking mode is a *protocol variable*, not a quality knob. Record it; never
  compare think-on against think-off as if it were the same run.
- Raise context only when the old context genuinely blocks, and never re-score
  prompts that already passed — scoring is deterministic.
- Truncated or corrupted JSONL must be trimmed, not resumed past.

## 7. Charts

The goal is the figure a reader can understand without the table. Generate them
from the election JSON so they never drift from the numbers.

```bash
cd diagnostic/scorecard/final_election
python3 render_charts.py 2026-12-grace-core.json --out charts/
```

Requires `matplotlib` (system `python3` has it; the scorecard `.venv` does not
currently install it). The script also writes `charts/summary.md` with the
weighted totals, gate/veto status, and the verdict against the incumbent.

Three figures, all 300 dpi, SVG + PNG, Okabe–Ito palette:

1. **Dumbbell vs incumbent.** One row per criterion, incumbent dot in grey,
   candidate dot in colour, line between. This is the decision figure: it shows
   *where* the challenger wins and where it regresses. It is more honest than a
   radar chart, which inflates area and hides the regression.
2. **Pareto scatter.** Weighted score (y) against decode tok/s at target ctx (x),
   bubble area = VRAM, incumbent marked with a star. The frontier is the set of
   models where you cannot improve speed without losing score. Anything behind
   the frontier is strictly worse — reject it without further debate.
3. **Headline benchmark bars.** Grouped bars, one group per benchmark
   (IFEval, IFBench, EvalPlus, Canvas), with 3-run min–max whiskers. Whiskers are
   mandatory; a bare bar hides run-to-run instability, which is criterion #5.

Rules of the house: no 3-D, no gradients, no radar for ranked comparison, direct
labels instead of a legend where possible, and every figure gets a one-line
caption in the decision record stating what the reader should conclude.

## 8. Decision record

Append one block per election to §9. Keep it short enough to read in a minute.

```
Election:   <id>
Role:       <grace-core | grace-front>
Date:       <YYYY-MM-DD>
Incumbent:  <label>   weighted score: <x>/100
Candidates: <label>   weighted score: <x>/100   gates: <n>/6   vetoes: <none|V1>
Deciding evidence: <the one criterion that actually separated them>
Result:     ELECT | HOLD (incumbent stays) | REJECT
Reason:     <one sentence, including the gut call if tie-break was used>
Artifacts:  <paths to the JSON, charts, and run dirs>
```

## 9. Election history

| Date | Role | Incumbent | Challenger(s) | Result | Deciding evidence |
|---|---|---|---|---|---|
| 2026-11-30 | `grace-front` | `nymphaea-rp` (51.8) | `ministral3-8b-abliterated-iq4xs` (65.8) | **Provisional: challenger leads +14.0** (80% coverage) | Persona +12.0 (70/30 blind, n=5). Incumbent +1.8 on instruction; challenger 0 vs 17 IFEval truncations. Not an election result until the 6th script is rated and the 20% unmeasured weight is filled. |

Backfill prior decisions from `REPORT_CARD.md` as **provisional** entries when
there is time; do not rewrite history as if the procedure existed then.

---

## Appendix A — election JSON

`final_election/election-template.json` is the fillable schema. Minimal shape:

```json
{
  "election": "2026-12-grace-core",
  "role": "grace-core",
  "date": "2026-12-01",
  "incumbent": "ministral3-8b-abliterated-iq4xs",
  "protocol": { "ctx": 28672, "quant": "IQ4_XS", "runtime": "llama.cpp b12826" },
  "criteria": [
    { "id": "agentic",   "label": "Agentic task completion", "weight": 25 },
    { "id": "instruct",  "label": "Instruction following",   "weight": 15 }
  ],
  "candidates": [
    {
      "id": "candidate-a",
      "label": "Candidate A",
      "gates":  { "G1": true, "G2": true, "G3": true, "G4": true, "G5": true, "G6": true },
      "vetoes": [],
      "scores": { "agentic": 8, "instruct": 7 },
      "metrics": { "decode_tps_8k": 62.0, "vram_mib": 18432 },
      "bench": {
        "IFEval":   { "strict": 0.88, "loose": 0.90 },
        "EvalPlus": { "humaneval_plus": 0.77, "mbpp_plus": 0.69 }
      }
    }
  ]
}
```

`render_charts.py` validates that weights sum to 100, that every candidate has a
score for every criterion, and that any candidate with a failed gate or a veto is
excluded from the ranking (it is still plotted, marked as excluded).

## Appendix B — why this is not just a number

A weighted score compresses a decision into one decimal. That is useful for
comparing candidates and dangerous for *trusting* them. The two guards are:

- **Gates first** — a model that cannot hold the context, fit the GPU, or keep
  up is not scored at all.
- **Vetoes last** — a model that looks excellent and fails the real task is
  rejected anyway.

The score decides between survivors. It does not decide whether a survivor is
safe to deploy. That is still your call, and §5.3 records it.
