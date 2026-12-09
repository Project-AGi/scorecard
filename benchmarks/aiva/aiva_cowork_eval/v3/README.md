# Co-work eval v3 — final-candidate verification

The pumped-up successor of co-work v1/v2 (formerly named fast-agent,
renamed co-work 2026-12-09; v1/v2 preserved as-is under `../v1/`
and `../v2/`). A co-worker / working-partner
agent is handed eighteen jobs of mixed difficulty in one session and
writes ONE Markdown file, `COWORK.md`, one section per job.

**Purpose: verify final candidates, not screen the field.** Screening
keeps using v1/v2 (`../v1/`, `../v2/`); their results stand. v3 is a
**new ruler** — scores are not comparable to v1 or v2, and a v3 score
must never be placed in a v1/v2 table. Run v3 only on models that
already survived screening
(e.g. the active back-end finalists and the idle-slot candidates).

## The eighteen jobs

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

No gating between jobs: every model runs all eighteen, scored per
job. A blank/missing section fails that job only. Difficulty mix:
6 simple, 8 medium, 4 long/complicated — a working partner's day,
not eighteen copies of the same task.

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
- **74 automated checks** (4 per job + 2 global) in
  `cowork_eval.py::static_checks`. Static only; the runner executes
  no model code. `--check-file COWORK.md` scores an existing file
  without a server.
- **Speed/VRAM are metrics, not gates** (`generation.json`).
- Fresh `results/<label>/` per run; `--output` root holds
  `summary.json`. Rejected runs go to `reject/`, kept forever.

Output is long (18 jobs, ≥3,000 words by check); default
`--max-tokens` is 49152 and request timeout 1800s, up from v1.

## Variant multiplication (robustness subscore)

`--variants N --seed S` adds N seeded whole-document variant runs
after the original protocol runs, at the winning temperature (or the
resolved temperature with `--single-run`). All eighteen jobs have
generators (`variant_gen.py`); none are no-variant. Each variant
paraphrases the job instructions and substitutes entities/numbers —
function/parameter/column names, region data (names permuted),
timestamps, MCP port/stock/confirmation, source percentages and
order, signup and response-time series, inbox order/times/invoice,
calendar names/cities/windows, nginx ports, meeting names/dates,
budget items/prices/discount/tax rates, conflicting figures, client
name/start date — and recomputes the exact ground truth the 74
checks verify against. Structural anchors are preserved by
construction (best month December, outlier row r06, inbox priority
roles, no valid calendar slot) while every checked value changes,
so a memorized answer scores roughly half against variant ground
truth. This is not a version bump — the scenario-set ID stays
aiva-cowork-v3.0, and `--check-file` still scores the original
fixture only.

Core anchor jobs always run in original wording in the original
runs. Variant runs land in `<label>-variant-<k>/` with their prompt
saved as `PROMPT.variant.md` and seed/count/index recorded in
checks.json; `summary.json` reports the robustness subscore (mean
variant score) and `core_vs_variant_gap` (mean original core
subscore − robustness). The same seed reproduces the same variants.
The unit tests prove the mock-good fixture, transformed by the same
substitutions, passes all 74 checks on variants while empty and
memorized answers fail.

## Human review (required)

Static checks verify presence and exact values; they cannot prove
the code is correct, the draft reply has the right tone, or the
recommendation is wise. A 74/74 without a recorded human review is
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
