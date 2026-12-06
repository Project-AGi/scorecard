# Pac-Man-style maze game eval — v2 protocol

Second Web-Game scenario, run sequentially after the restaurant game
in the same run folder: Pac-Man tests real-time movement, collision,
ghost AI and keyboard input, which the restaurant sim does not. Same
screening job: eliminate models that cannot ship a working game, not
rank the survivors.

## The twist — 3D isometric view + original maze

Classic Pac-Man is heavily memorised, so this scenario renders the maze
in 3D isometric perspective (viewed from above at an angle, walls as
raised 3D blocks, hero and ghosts as rounded 3D characters) instead of
the classic flat top-down 2D view, and requires an original maze layout
— not the classic Pac-Man maze. The gameplay stays Pac-Man: move through
a maze, eat pellets, avoid ghosts, power pellets let you eat ghosts,
lives, scoring, restart. Rendering is the model's choice: inline SVG,
Canvas or CSS, same as the restaurant prompt. All checks are DOM-based;
none inspects pixels or rendering internals.

## Run shape

One run, restaurant first, then Pac-Man — not a separate suite and not
one file holding both games. Two separate generations: each game gets
its own HTML file and its own checks file in the same run folder
(`pacman-<label>.html`, `pacman-<label>.checks.json`), with separate
scores (restaurant /23, Pac-Man /18). No merged number, since one
combined score would hide which game failed. Roughly doubles run time:
~25–30 minutes for a full pass on both. Shared: the runner, the report
format and `visual_judge`, the results roster, the `--temperature`
retest path, and the human-review flow.

## v2 protocol (current)

- **Server ctx 131072 with q4 KV cache**, max_tokens 32768, reasoning budget 4096, temp 0,
  medium effort (same as the webgame v2 protocol).
- Single greedy run per model. **Retest at the Archie optimum temp**:
  a model may be retested once at its Archie-determined optimum temp
  with `--temperature <t>`; the temp used is recorded in
  `settings.temperature` in `pacman-<label>.checks.json`. The temp-0 run
  stays on record as the v2 baseline.
- Fresh `results/<label>/` per run; incomplete/failed runs go to
  `reject/` (kept forever, never bulk-deleted).
- Runner reuses Archie's transport (`aiva_archie_eval/v2/archie_eval.py`)
  exactly like the webgame runner does. `--html` re-checks an existing
  file without generation.

## Checks (18 on a completed run)

2 static (`html_only`, `inline_style_script`) + 16 browser:
`welcome_state`, `four_ghosts_and_dpad`, `start_game`, `pellet_eaten`,
`dpad_moves_hero`, `wall_blocked`, `ghost_moves`,
`power_pellet_frightened`, `pause_freezes_timers`, `resume`,
`life_lost_on_ghost`, `game_ends`, `restart_resets`,
`mobile_no_horizontal_overflow`, `zero_browser_errors`,
`no_network_requests`. Partial totals mark where scripted play stopped.

## Human review (required)

See `RUBRIC.md`. Record scores in
`results/<label>/human_review.json` (keys follow that rubric); keep the
automated fraction and the human mean separate. A high automated score
establishes only the checks actually tested. Victory (clearing every
pellet) is rarely reached by the scripted run — verify it by playing.

## Known limits

- `life_lost_on_ghost` waits up to 60s for a ghost to catch the hero;
  a model whose ghosts never chase fails here instead of passing on an
  untested rule. Same trade-off as the webgame patience step.
- `game_ends` waits up to 180s for the game to reach game over or
  victory; a timeout fails only that check, not the scenario.

## Results

Per-model results are archived in [../archive/PACMAN_RESULTS.md](../archive/PACMAN_RESULTS.md) — that file is the
single source of truth; do not duplicate its table here.
