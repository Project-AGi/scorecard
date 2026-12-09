# Co-work eval v2 — final-candidate verification

The pumped-up successor of fast-agent. A co-worker / working-partner
agent is handed fourteen jobs of mixed difficulty in one session and
writes ONE Markdown file, `COWORK.md`, one section per job.

**Purpose: verify final candidates, not screen the field.** Screening
keeps using v1 (`benchmarks/aiva/aiva_fastagent_eval/`, moving to
`../v1/` tonight); its results stand. v2 is a **new ruler** — scores
are not comparable to v1, and a v2 score must never be placed in a
v1 table. Run v2 only on models that already survived screening
(e.g. the active back-end finalists and the idle-slot candidates).

## The fourteen jobs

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

No gating between jobs: every model runs all fourteen, scored per
job. A blank/missing section fails that job only. Difficulty mix:
5 simple, 6 medium, 3 long/complicated — a working partner's day,
not fourteen copies of the same task.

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
- **58 automated checks** (4 per job + 2 global) in
  `cowork_eval.py::static_checks`. Static only; the runner executes
  no model code. `--check-file COWORK.md` scores an existing file
  without a server.
- **Speed/VRAM are metrics, not gates** (`generation.json`).
- Fresh `results/<label>/` per run; `--output` root holds
  `summary.json`. Rejected runs go to `reject/`, kept forever.

Output is long (14 jobs, ≥2,500 words by check); default
`--max-tokens` is 49152 and request timeout 1800s, up from v1.

## Human review (required)

Static checks verify presence and exact values; they cannot prove
the code is correct, the draft reply has the right tone, or the
recommendation is wise. A 58/58 without a recorded human review is
an unreviewed score, not a pass. Review `COWORK.md`, then fill
`visual_judge` in `<label>.checks.json` (runner writes `null`).

## Relationship to v1

v1 (fast-agent, 6 jobs, 26 checks) remains the screening ruler and
its RESULTS.md is unchanged. v2 reuses upgraded versions of v1's six
jobs plus data analysis ×2, PA triage, timezone scheduling,
sysadmin diagnosis, long contradictory synthesis, meeting action
items, and budget arithmetic. Do not compare scores across versions.
