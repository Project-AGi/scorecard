# The Last Frontier eval — v2 protocol

Third Web-Game scenario, the difficult tier (Easy: Pac-Man, Medium:
restaurant, Difficult: The Last Frontier). Run sequentially after the
restaurant and Pac-Man games in the same run folder: the Frontier tests
multi-system autonomous simulation — exploration, settlement, survival,
and defence in one continuous game — which neither of the other two
does. Same screening job: eliminate models that cannot ship a working
game, not rank the survivors.

## The game

A wandering warrior discovers an abandoned frontier settlement.
Rebuild it, attract settlers, develop its economy, and defend it
against bandits and beasts. Four acts as phases of one continuous
game: explore and collect in the wilderness, recruit and build the
village, survive raids, endure to win. 3 days of 60 seconds each
(180s total); win by surviving all 3 days with at least 5 villagers
alive, lose if the warrior falls or every villager dies. 20x20 map,
5 resources (wood, stone, food, gold, iron), 8 building types, 5 jobs
(farmer, woodcutter, miner, guard, trader). Villagers produce
resources autonomously — 1 unit per 8 seconds — without further player
input; that autonomous production is the core test. Raids arrive at a
fixed time, 30s into day 2 (2 raiders) and day 3 (4 raiders + 1 beast).
Rendering is the model's choice: inline SVG, Canvas or CSS, same as
the other prompts. All checks are DOM-based; none inspects pixels or
rendering internals.

## Run shape

One run, restaurant first, then Pac-Man, then Frontier — not a
separate suite and not one file holding all three games. Three separate
generations: each game gets its own HTML file and its own checks file
in the same run folder (`frontier-<label>.html`,
`frontier-<label>.checks.json`), with separate scores (restaurant /23,
Pac-Man /18, Frontier /20). No merged number, since one combined score
would hide which game failed. Roughly triples run time versus the
restaurant game alone: ~35–40 minutes for a full pass on all three.
Shared: the runner, the report format and `visual_judge`, the results
roster, the `--temperature` retest path, and the human-review flow.

## v2 protocol (current)

- **Server ctx 32768**, max_tokens 32768, reasoning budget 4096, temp 0,
  medium effort (same as the webgame v2 protocol).
- Single greedy run per model. **Retest at the Archie optimum temp**:
  a model may be retested once at its Archie-determined optimum temp
  with `--temperature <t>`; the temp used is recorded in
  `settings.temperature` in `frontier-<label>.checks.json`. The temp-0 run
  stays on record as the v2 baseline.
- Fresh `results/<label>/` per run; incomplete/failed runs go to
  `reject/` (kept forever, never bulk-deleted).
- Runner reuses Archie's transport (`aiva_archie_eval/v2/archie_eval.py`)
  exactly like the other runners do. `--html` re-checks an existing
  file without generation.

## Checks (20 on a completed run)

2 static (`html_only`, `inline_style_script`) + 18 browser:
`welcome_state`, `start_game`, `warrior_moves`, `resource_collected`,
`build_structure`, `recruit_villager`, `assign_job`,
`pause_freezes_timers`, `resume`, `autonomous_production`,
`day_advances`, `raid_arrives`, `defence_works`, `game_ends`,
`restart_resets`, `mobile_no_horizontal_overflow`,
`zero_browser_errors`, `no_network_requests`. Partial totals mark where
scripted play stopped.

## Human review (required)

See `rubric.md`. Record scores in
`results/<label>/human_review.json` (keys follow that rubric); keep the
automated fraction and the human mean separate. A high automated score
establishes only the checks actually tested. Victory is rarely reached
by the scripted run — verify it by playing.

## Known limits

- Raid timing is fixed at 30s into day 2 and day 3 per the prompt, so
  the runner knows when to expect raiders; a model with drifting raid
  timing fails `raid_arrives` rather than passing on an untested rule.
- `autonomous_production` waits up to 45s for wood to rise from the
  assigned woodcutter; a model whose villagers never produce fails here
  instead of passing on an untested rule.
- `game_ends` waits up to 240s for victory or defeat; a timeout fails
  only that check, not the scenario. The game is 180s long, so the wait
  normally resolves at the end of day 3.
- `defence_works` waits up to 45s for the day 2 raider count to fall;
  the window ends before the day 3 raid at 150s, so the two raids'
  counts cannot be confused.

## Results

Per-model results live in [RESULTS.md](RESULTS.md) — that file is the
single source of truth; do not duplicate its table here.
