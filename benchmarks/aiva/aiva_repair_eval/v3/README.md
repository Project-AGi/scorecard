# AIVA repair eval — v2

Two modes. **Self-repair**: each model repairs **its own** filed failures:
the broken HTML plus the failed check names/details go back in, up to
**2 turns**, and the *same* checker from the originating suite
(`aiva_archie_eval` or `aiva_webgame_eval`) judges every turn. Stop early
on a full pass.

**Cross-repair** (fair comparison): every model repairs the **same**
fixed sources (see below), so denominators and difficulty are identical
across the field. Self-repair rows are not comparable across models —
filed denominators range from 3 to 23 and some inputs arrive with 0–1
failures (`qwen4-gsq` restaurant was already 23/23). Use `--cross` for
cross-repair runs: neutral authorship framing ("Another model wrote …",
the default "You wrote …" is a false premise on another model's artifact) and the
report is tagged `cross:true`. Same turns, same checker, label tag
`-xrepair-` (e.g. `<model>-xrepair-m4`) instead of `-repair-`.

Run: `repair_eval.py --base-url ... --model ... --backend ... --suite
{archie,restaurant} --input <orig output dir> --turns 2 [--cross] --label ... --output ...`
(run `--help` for full flags). One generation per turn in `turnN/`, final
artifact + `label.checks.json` (turns history, orig→final delta) at top level.
Temperature: single run at the model's Archie optimum temp, supplied via
`AIVA_ARCHIE_TEMP` (the runner takes the transport default and records no
temperature in the artifact — the `t00`/`t07`/`t10` label tag is the record).

Score: **recovery rate** (fail→full pass), partial credit as passed-count
delta, cost as turns used + elapsed. A model that can't fix its own wiring
with the error log in context is not a co-work candidate.

`--ship` adds the production-grade tier after functional recovery (≤2 more
turns, scored separately): zero console *warnings*, keyboard reachability +
Enter-activation of every control, no overflow at 390/768/1440,
`prefers-reduced-motion` + `:focus-visible` in CSS, double-action robustness.
A model can win "recovered" without winning "shippable". Aesthetics stay
explicitly ungraded.

## Frozen sources (`sources/`, anonymized snapshot)

Two frozen input artifacts live in `sources/` for repeatable cross-repair runs
(no model/origin metadata in filenames or contents; see `sources/MANIFEST.json`
for hashes). Point `--input` at the source dir.

### `sources/m4/` (Archie, repair-ruler 15/25 — 10 fails)

Failing checks (the repair target):
- `mentions_webui` — missing "webui" / WebUI term
- `mentions_rosbridge` — missing "rosbridge"
- `mentions_telepathy` — missing "telepathy"
- `mentions_interactive` — missing "interactive"
- `mentions_llama_cpp` — missing "llama.cpp" / llama_cpp
- `mentions_ministral` — missing "ministral"
- `mentions_canvas` — missing "canvas"
- `mentions_launch_sh` — missing "launch.sh"
- `browser_zero_errors` — browser console/runtime errors on load
- `has_real_motion` — no real motion detected after Play

Static structure/render checks pass; the break is missing required Archie terms
+ console error + no real motion.

### `sources/restaurant/` (WebGame restaurant, native 9/11 — 2 fails)

Failing checks (the repair target):
- `wrong_dish_rejected` — serving the wrong dish is not rejected as expected
- `browser_scenario_completed` — scripted browser scenario does not complete

The rest of the 11-check pack passes (loads, start day, seat, cook, pay/free,
pause/resume, timer). Genuine gameplay bugs, not a contract/denom-degenerate
artifact.
