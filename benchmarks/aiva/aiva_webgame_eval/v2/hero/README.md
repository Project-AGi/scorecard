# Hero's Trial eval — v2 protocol

Third Web-Game scenario, the difficult tier (Easy: Pac-Man, Medium:
restaurant, Difficult: Hero's Trial). Run sequentially after the
restaurant and Pac-Man games in the same run folder: the Hero tests a
number-gated path-choice puzzle — power numbers versus enemy levels,
chest detours, and a boss — which neither of the other two does. Same
screening job: eliminate models that cannot ship a working game, not
rank the survivors. This scenario replaces The Last Frontier, deleted
2026-12-05 by the user's call.

## The game

A hero enters a stone trial arena. Every enemy shows its level; only
an enemy whose level is below the hero's power can be defeated, in one
hit. Defeating enemies grants +10 power and gold equal to the enemy's
level; red chests grant +10/+15/+20 power. Pick a route that grows the
hero strong enough to beat the boss Bone King at level 100. 12x12
isometric stone arena, 7 enemies, 3 chests, one gatekeeper at level 50
standing directly above the spawn to teach the gating rule. Enemies
are stationary sentries; the hero is player-controlled (arrows/WASD
or d-pad, bump combat or the Attack button). Win by defeating the
Bone King, lose if the hero's HP reaches 0 (a failed attack against a
stronger enemy costs 10 HP). Rendering is the model's choice: inline
SVG, Canvas or CSS, same as the other prompts. All checks are
DOM-based; none inspects pixels or rendering internals.

## Run shape

One run, restaurant first, then Pac-Man, then Hero — not a
separate suite and not one file holding all three games. Three separate
generations: each game gets its own HTML file and its own checks file
in the same run folder (`hero-<label>.html`,
`hero-<label>.checks.json`), with separate scores (restaurant /23,
Pac-Man /18, Hero /19). No merged number, since one combined score
would hide which game failed. Roughly 30 minutes for a full pass on
all three. Shared: the runner, the report format and `visual_judge`,
the results roster, the `--temperature` retest path, and the
human-review flow.

## v2 protocol (current)

- **Server ctx 32768**, max_tokens 32768, reasoning budget 4096, temp 0,
  medium effort (same as the webgame v2 protocol).
- Single greedy run per model. **Retest at the Archie optimum temp**:
  a model may be retested once at its Archie-determined optimum temp
  with `--temperature <t>`; the temp used is recorded in
  `settings.temperature` in `hero-<label>.checks.json`. The temp-0 run
  stays on record as the v2 baseline.
- Fresh `results/<label>/` per run; incomplete/failed runs go to
  `reject/` (kept forever, never bulk-deleted).
- Runner reuses Archie's transport (`aiva_archie_eval/v2/archie_eval.py`)
  exactly like the other runners do. `--html` re-checks an existing
  file without generation.

## Checks (19 on a completed run)

2 static (`html_only`, `inline_style_script`) + 17 browser:
`welcome_state`, `start_game`, `strong_enemy_blocks`, `hero_moves`,
`chest_opens`, `dpad_moves_hero`, `attack_works`, `power_grows`,
`pause_freezes_timers`, `resume`, `boss_or_win`, `game_ends`,
`restart_resets`, `mobile_no_horizontal_overflow`,
`zero_browser_errors`, `no_network_requests`. Partial totals mark where
scripted play stopped.

## Human review (required)

See `rubric.md`. Record scores in
`results/<label>/human_review.json` (keys follow that rubric); keep the
automated fraction and the human mean separate. A high automated score
establishes only the checks actually tested. Victory is reached by the
scripted run — verify it by playing.

## Known limits

- The arena layout, enemy levels, chest bonuses, and combat rule are
  all pinned in the prompt, so the runner knows the exact route to the
  boss; a model that moves an enemy, changes a level, or rebalances
  combat fails the affected check rather than passing on an untested
  rule.
- `strong_enemy_blocks` is checked before the main route (the
  gatekeeper costs 10 HP) and the run restarts immediately after, so
  the route below always starts from full HP and power 10.
- `boss_or_win` requires phase `victory` with 0 enemies remaining; a
  model whose boss never falls fails here even if every other fight
  works.
- `game_ends` waits only 15s for a terminal phase because victory
  should already have happened by the end of the scripted route; a
  timeout fails only that check, not the scenario.

## Results

Per-model results live in [RESULTS.md](RESULTS.md) — that file is the
single source of truth; do not duplicate its table here.
