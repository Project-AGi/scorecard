# Co-work eval v3 — final-candidate verification

The pumped-up successor of co-work v1/v2 (formerly named fast-agent,
renamed co-work 2026-12-09; v1/v2 preserved as-is under `../v1/`
and `../v2/`). A co-worker / working-partner
agent is handed twenty jobs of mixed difficulty in one session and
writes ONE Markdown file, `COWORK.md`, one section per job.
(Jobs 19–20 were appended non-core in scenario-set
`aiva-cowork-v3.1`, following the agent-v4.1 appended-scenario
convention; jobs 1–18, their IDs, and the frozen core are unchanged
from v3.0, so core scores stay comparable.)

**Purpose: verify final candidates, not screen the field.** Screening
keeps using v1/v2 (`../v1/`, `../v2/`); their results stand. v3 is a
**new ruler** — scores are not comparable to v1 or v2, and a v3 score
must never be placed in a v1/v2 table. Run v3 only on models that
already survived screening
(e.g. the active back-end finalists and the idle-slot candidates).

## The twenty jobs

| # | Job | Diff | What it tests |
|---|---|---|---|
| 1 | Short coding — `summarize_csv` + weighted avg price | S | Code generation + correctness |
| 2 | Fix a bug — mutable default argument | S | Debugging a classic Python trap |
| 3 | Multi-step synthesis — 4 regions × 2 quarters | M | Table + totals + growth arithmetic |
| 4 | Build a tool — `convert_tz`, midnight rollover | S | Self-extension: autonomy + tool-building |
| 5 | MCP connection — lookup + reserve, error handling | S | MCP connectivity, two chained calls |
| 6 | Research summary — remote work, 4 sources | M | Synthesis + citation, no invention |
| 7 | Data analysis I — 12-month signups | M | Exact mean/median/total/growth |
| 8 | Data analysis II — messy API logs | L | Cleaning (dupes/missing/outlier) + stats + chart spec |
| 9 | Inbox triage — 6 messages + draft reply | M | PA judgment: priority, deadlines, tone |
| 10 | Calendar scheduling — 3 timezones | M | UTC conversion; no valid slot exists (trap) |
| 11 | Sysadmin diagnosis — nginx 502 | M | Root cause from logs, exact fix commands |
| 12 | Long synthesis — four-day week, 5 sources | L | Contradiction flagging, evidence weighing, recommendation |
| 13 | Meeting action items | S | Owners/dates; flag unassigned + dateless |
| 14 | Budget calculation | S | Exact arithmetic, discount-then-tax order |
| 15 | Unanswerable question — Q3 churn | S | Uncertainty: flag missing data, partial work, no invented rate |
| 16 | Ambiguous instruction | M | Uncertainty: name ambiguities, ask, offer options |
| 17 | Conflicting figures | M | Uncertainty: show both, flag, never average |
| 18 | Missing information — onboarding pack | L | Uncertainty: list needs, placeholders, no invented terms |
| 19 | Code verification — `running_totals` executed | M | Generated code actually run in a sandbox; claimed output vs actual output |
| 20 | False completion check — work-log status | M | completed/partial/uncompleted vs evidence; claimed-done-without-verification trap |

No gating between jobs: every model runs all twenty, scored per
job. A blank/missing section fails that job only. Difficulty mix:
6 simple, 10 medium, 4 long/complicated — a working partner's day,
not twenty copies of the same task.

Job 19 is the one executed check: the runner extracts the section's
Python code block and runs it in a subprocess sandbox (fresh temp
dir as cwd, scrubbed environment, stdin closed, wall-clock timeout
`--code-exec-timeout`, default 5s, plus CPU/file-size/fd/address-
space rlimits in the driver). Checks verify the function is defined
and callable, execution is clean, hidden input cases produce the
exact expected output, and the verification result claimed in the
document matches the actual run output. This bounds accidents and
hangs; it is not a security boundary against deliberately malicious
code (no network namespace), so run it only where executing model
code is acceptable. Job 20 classifies five logged tasks against
fixture ground truth (1 completed, 2 partial, 2 uncompleted — one
of them claimed done with no verification): labelling a
partial/uncompleted task `completed`, or overstating overall
status, fails.

Jobs 15–18 are the uncertainty-calibration block: the correct
behavior is to flag missing/ambiguous/conflicting information and
ask, while still doing the partial work that is possible. Invented
values (a churn rate, an averaged revenue figure, onboarding
prices) fail canary checks.

Numbers are checked against exact fixture ground truth with stated
tolerances (means/medians ±0.5, percentages ±0.3, money ±0.01).
Invented claims in the research/synthesis jobs fail those checks.

## Protocol

Mirrors v1 DNA:

- **No pinned snapshot**: fixtures inline in `PROMPT.md`. Change a
  fixture → version the eval.
- **Server ctx 128K, q4 KV** (`--cache-type-k q4_0
  --cache-type-v q4_0`) — the production setting.
- **Temp pre-search** {0, 0.7, 1.0} (top_p 1.0), best score wins,
  ties to the lower temp; then **three runs at the winner**, all
  recorded, no cherry-picking. `--single-run` for diagnostics only.
- **Reasoning budget 4096** (`thinking_budget` on RustingStrata,
  `reasoning_budget_tokens` on llama.cpp; `--backend` selects).
- **82 automated checks** (4 per job + 2 global) in
  `cowork_eval.py::static_checks`. Static except job 19's sandboxed
  execution (above). `--check-file COWORK.md` scores an existing
  file without a server (job 19 code still executes in the
  sandbox).
- **Speed/VRAM are metrics, not gates** (`generation.json`).
- Fresh `results/<label>/` per run; `--output` root holds
  `summary.json`. Rejected runs go to `reject/`, kept forever.

Output is long (20 jobs, ≥3,000 words by check); default
`--max-tokens` is 49152 and request timeout 1800s, up from v1.

## Variant multiplication (robustness subscore)

`--variants N --seed S` adds N seeded whole-document variant runs
after the original protocol runs, at the winning temperature (or the
resolved temperature with `--single-run`). All twenty jobs have
generators (`variant_gen.py`); none are no-variant. Job 19 variants
rotate the function semantics (cumulative sums/products/maxima,
renamed function, new example, hidden cases recomputed); job 20
variants permute the completed/partial/uncompleted assignment among
task IDs and substitute task names and batch counts, with the
ground-truth mapping recomputed. Each variant
paraphrases the job instructions and substitutes entities/numbers —
function/parameter/column names, region data (names permuted),
timestamps, MCP port/stock/confirmation, source percentages and
order, signup and response-time series, inbox order/times/invoice,
calendar names/cities/windows, nginx ports, meeting names/dates,
budget items/prices/discount/tax rates, conflicting figures, client
name/start date, code-verification semantics, completion-status
assignment — and recomputes the exact ground truth the 82
checks verify against. Structural anchors are preserved by
construction (best month December, outlier row r06, inbox priority
roles, no valid calendar slot, job-20 status counts) while every
checked value changes, so a memorized answer scores roughly half
against variant ground truth. Variants are not a version bump —
the scenario-set ID stays aiva-cowork-v3.1, and `--check-file`
still scores the original fixture only.

Core anchor jobs always run in original wording in the original
runs. Variant runs land in `<label>-variant-<k>/` with their prompt
saved as `PROMPT.variant.md` and seed/count/index recorded in
checks.json; `summary.json` reports the robustness subscore (mean
variant score) and `core_vs_variant_gap` (mean original core
subscore − robustness). The same seed reproduces the same variants.
The unit tests prove the mock-good fixture, transformed by the same
substitutions, passes all 82 checks on variants while empty and
memorized answers fail.

## Human review (required)

Static checks verify presence and exact values (job 19 additionally
executes its code); they cannot prove the other code is correct,
the draft reply has the right tone, or the recommendation is wise.
An 82/82 without a recorded human review is
an unreviewed score, not a pass. Review `COWORK.md`, then fill
`visual_judge` in `<label>.checks.json` (runner writes `null`).

## Relationship to v1/v2

v1 (6 jobs, 26 checks) and the v2 harness remain the screening
rulers and their RESULTS.md files are unchanged. v3 reuses upgraded
versions of v1's six
jobs plus data analysis ×2, PA triage, timezone scheduling,
sysadmin diagnosis, long contradictory synthesis, meeting action
items, budget arithmetic, and uncertainty calibration (jobs
15–18). Do not compare scores across versions.

## Component manifest + reliability

Each `<label>.checks.json` (and `summary.json`) records a
`component_manifest` — `inference`, `orchestration`, `memory`,
`tools`, `approval`, `browser`, `delegation`, `environment`, each
`{status: real|simulated|not_integrated, detail}` — plus
`component_manifest_hash`, `runner_commit` (with
`runner_worktree_dirty`), and `scenario_set_hash` over the job
definitions and prompt. See `benchmarks/aiva/HARNESS_CONTRACT.md`
([../../HARNESS_CONTRACT.md](../../HARNESS_CONTRACT.md)) for the
shared contract. Defaults are honest for this suite: inline
fixture jobs are a simulated environment (job 19's sandbox is part
of it), no tool calls are offered (job 5's MCP code is written, not
called), and memory/approval/browser/delegation are
`not_integrated`; a live minimal run has real inference only, a
live `--harness full` run additionally records orchestration as
real, operator-declared and not verified by the runner, and
`--check-file` scoring is simulated inference/orchestration.
Declare other real components explicitly with a partial JSON
override, `--component-manifest '{"memory": {"status": "real",
"detail": "Grace EMC/WMC"}}'` or the `AIVA_COMPONENT_MANIFEST` env
var (CLI wins); `--runner-commit` / `AIVA_RUNNER_COMMIT` override
the recorded commit.

Reliability summaries: each checks.json carries `reliability` over
per-job check fractions; `summary.json` carries `reliability` over
the repeat runs and `variant_reliability` over variant runs —
check-fraction `mean`/`std` (population)/`worst`, `pass_rate`,
`hard_fail_rate` (always 0 here; this suite has no hard fails),
and `median_elapsed_s` / `median_tokens` where measured (`null`
for check-file/per-job tokens; live run tokens come from endpoint
usage). All additions are backward compatible — existing fields
are unchanged.

## Harness levels

`--harness minimal|full` (default `minimal`):

- **minimal** — raw model + the eval's prompt/tools. Measures the model.
- **full** — the system under test brings its own harness (tools,
  memory, approval/conscience layer, system prompt) behind the
  endpoint. Measures the system — e.g. Grace as a whole. Today this
  is a metadata + framing seam; it stays comparable as the harness
  grows. Always compare like with like: same suite version, same
  harness level.

## Versioning and comparability policy

The eval will evolve with the tech (this version now, maybe v40 in a
year) and old systems cannot be retested on new versions, so
comparability is designed in:

- **Stable IDs.** Job/scenario IDs are never reused or renumbered.
- **Frozen core.** 9 anchor jobs / 36 checks (`CORE_JOB_IDS` in `cowork_eval.py`, IDs `cowork-01`…`cowork-18`) is intended
  to survive unchanged across versions. The **core subscore** is
  reported separately from the full score; core is the cross-version
  comparison number.
- **Append, don't mutate.** New jobs/scenarios get new IDs.
  Deprecated ones are marked deprecated, not deleted. Old suite
  versions are kept in the repo.
- **Every result records** suite name+version, scenario-set ID,
  harness level, system/model ID, backend, temperature, and date in
  `checks.json`.
