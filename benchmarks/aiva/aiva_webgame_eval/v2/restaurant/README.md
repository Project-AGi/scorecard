# Restaurant sim eval — v2 protocol

Medium tier of the Web-Game v2 three-scenario screen (Easy: Pac-Man,
Difficult: Hero's Trial). Overview and shared rules:
[../README.md](../README.md).

## Protocol

- **Server ctx 131072 with q4 KV cache**, max_tokens 32768, reasoning budget 4096, temp 0,
  medium effort (128K default since 2026-12-06; q4 KV required at 128K).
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
- Fresh `../results/<label>/` per run; incomplete/failed runs go to
  `../reject/` (kept forever, never bulk-deleted). Results and rejects
  live at the v2 level, shared with the Pac-Man and Hero scenarios.

## Human review (required)

See the shared rules in [../README.md](../README.md). Score the game
against [RUBRIC.md](RUBRIC.md); `visual_judge` in `<label>.checks.json`
stays `null` until a real review is performed.

## Results

The restaurant roster is archived in
[../archive/RESTAURANT_RESULTS.md](../archive/RESTAURANT_RESULTS.md). The
cross-scenario coverage index is in
[../archive/RESULTS.md](../archive/RESULTS.md).

