# Restaurant sim eval — v2 protocol

v1 is frozen under `../v1/` (runner, prompt, results, `RESULTS.md`). Do not
mix v1 and v2 scores.

## v2 protocol (current)

- **Server ctx 32768**, max_tokens 32768, reasoning budget 4096, temp 0,
  medium effort (unchanged from v1 — 32K already had 2× headroom).
- Sampling is not varied in v2 restaurant (single greedy run per model,
  temp 0 by default). If a future revision adds a sampling search, it
  becomes v3, not an edit here.
- **Retest at the Archie optimum temp**: a model may be retested once at
  its Archie-determined optimum temp — the winning sampling of Archie's
  t0/t0.7/t1.0 pre-search (best score, ties to the lower temp) — with
  `--temperature <t>`. The temp used is recorded in
  `settings.temperature` in `<label>.checks.json`; quote it with the
  score. The temp-0 run stays on record as the v2 baseline. This is a
  single run at a chosen temp, not a sampling search, so it stays v2.
- **Patience pinned to 30s** in the prompt (since 2026-12-02; earlier v2
  runs used the unpinned prompt — their `prompt_sha256` differs). The
  runner waits the seated table's patience + 15s (floor 30s, cap 75s) for
  an abandonment; a timeout fails only the patience check, not the scenario.
- **Tables 2–4 are exercised** (since 2026-12-02): after table 1's serve
  cycle, each other table is clicked once a customer is waiting and must
  seat them (state `ordered`, valid dish). Three new checks
  (`table_2/3/4_seats_customer`); the total is now 23 (was 20). A failure
  fails only that table's check, never the scenario.
- Fresh `results/<label>/` per run; incomplete/failed runs go to `reject/`
  (kept forever, never bulk-deleted).

## Human review (required)

The automated checks exercise the DOM contract and selected interactions.
They cannot prove the artwork matches state, every rule is implemented,
or the game looks professional. A 23/23 without a recorded human review
is an unreviewed score, not a pass. Review the screenshots, play the game,
and score it against [rubric.md](rubric.md); report visual/judge scores
separately. `visual_judge` in `<label>.checks.json` stays `null` until a
real review is performed. See the shared
[preliminary screen review](../../aiva_screen_human_review.md) for how
Archie and Web-Game together form the screen.

Partial scores are never ranked against complete ones: a run that dies
mid-scenario keeps only the checks it actually passed, so check
`scenario_complete` in the checks file before quoting a number.

## Results

Per-model results live in [RESULTS.md](RESULTS.md) — that file is the
single source of truth; do not duplicate its table here. Folders:
`results/<model>/` (screening runs + locked runs), rejects in `reject/`.
