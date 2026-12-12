# Web-Game eval — v3 (one-pass vs autonomous refinement, visual quality)

Same three games as v2, no more complicated: restaurant, Pac-Man-style maze,
Hero's Trial. What v3 adds is measurement v2 could not make — **can a model
improve its own game over several passes, and does the result actually look
like a game?** v1/v2 are untouched under `../v1/` and `../v2/`; v3 is
self-contained and runnable side by side.

**v3 scores are not comparable with v1 or v2.** The prompts carry a higher
visual bar, Track B gets feedback and up to five generations, and the
denominator changed (below). Never put a v2 and a v3 number in one column,
and never merge the three games into one number — one combined score hides
which board failed.

| # | Game | Runner | Checks | Prompt |
|---|---|---|---:|---|
| 1 | Restaurant sim | [`restaurant/restaurant_eval.py`](restaurant/restaurant_eval.py) | 24 | [`restaurant/PROMPT.md`](restaurant/PROMPT.md) |
| 2 | Pac-Man 3D maze | [`pacman/pacman_eval.py`](pacman/pacman_eval.py) | 19 | [`pacman/PROMPT.md`](pacman/PROMPT.md) |
| 3 | Hero's Trial | [`hero/hero_eval.py`](hero/hero_eval.py) | 19 | [`hero/PROMPT.md`](hero/PROMPT.md) |

Shared runner: [`webgame_eval.py`](webgame_eval.py). Human rubric:
[`RUBRIC.md`](RUBRIC.md). Roster: [`RESULTS.md`](RESULTS.md).

## The two tracks

**Track A — one-pass.** Generate once, no revision. The model is given the
bare game prompt and is **not told refinement exists** (a test asserts the
prompts contain no such hint).

**Track B — multi-pass, maximum 5 passes including the initial one.**
Pass 1 is byte-identical to Track A — same bare prompt, same silence about
what follows — so Track A and Track B pass 1 are the same measurement and
the refinement gain is real, not a prompt difference. Then:

| Pass | Priority |
|---|---|
| 1 | create |
| 2 | self-review and fix |
| 3 | functional completeness |
| 4 | visual quality |
| 5 | final |

Priorities, not rigid assignments: the prompt says so, and a model may fix a
crash on the visual pass. **Automated checks run on every pass.**
Checkpoints are P1/P3/P5; human review covers **P1 and the final pass** (P5,
or the early-stop pass).

### Track B feedback — autonomous, same for every model

Each refinement pass receives the specification, its own previous HTML, and
exactly this feedback:

- automated check **names with pass/fail only**;
- **browser console errors**;
- a **desktop screenshot, only with `--vision`** for a vision model
  (requested/attached is recorded in `pass-N/feedback.json`).

No human comments, no checker source, no check details — details can carry
expected values beyond the specification, so they never leave the runner.
Whether a run had vision feedback is part of its provenance; do not compare
a vision Track B run against a text-only one without saying so.

A **collaborative** variant (a human commenting between passes) is a
legitimate separate, optional experiment — it measures a model-plus-human
pair, not the model. It is deliberately **not implemented here** (no UI, no
flag); if run by hand it must be labelled as its own track and never ranked
against Track A or B.

### Early stop

Track B stops before pass 5 only when the **critical checks pass** and there
have been **two consecutive negligible improvements**. Negligible means no
automated gain **and** barely any edit (≤20 changed lines or <2% diff
ratio) — the edit half matters, because a visual pass that rewrites the art
without moving the check count is real work, not a reason to stop. Actual
passes and the stop reason are recorded; a stopped run is not padded to five.

## Automated checks: frozen core, denominator fixed

Check code was copied from v2 (dev `bc633405`) into
`<game>/<game>_checks.py` with the **same stable IDs and the same scripted
play**, so v3 is self-contained. One change: v2 recorded
`browser_scenario_completed` only on abort, so a completed run filed one
check fewer than an aborted one (restaurant 23 vs 24, pacman/hero 18 vs 19)
— not the same ruler. **v3 always records it, pass or fail**, and the runner
backfills any missing canonical ID as failed-skipped, so every run of a game
files the same denominator: restaurant **24**, pacman **19**, hero **19**
(2 static + canonical middle + terminal + `zero_browser_errors` +
`no_network_requests`).

**Critical checks** define "acceptable"/"playable" — the core loop works end
to end (static shape, welcome, start, the game's central action, scenario
completed; the exact tuple is `CRITICAL_CHECKS` in each checks module and is
copied into every `summary.json`). They never substitute for the full
fraction or human review.

If the browser itself never launches, artifacts and a full-denominator
record are kept with `score_banked: false`, the run stops, and the CLI exits
2. A broken environment is not a model failure; rerun in a healthy one.

## Scoring: subscores, no composite

There is **no composite score** in v3, on purpose. Report, per game and per
track:

1. **Automated functional** — passed/total per pass, initial, final,
   improvement, regressions.
2. **Human visual**, **human game design/experience**, and **human
   responsiveness/accessibility** — three separate 1–5 subscores from
   [`RUBRIC.md`](RUBRIC.md), for P1 and the final pass.
3. **Cost** — passes used, passes to acceptable, total time, total tokens.

Automated and human numbers are never blended, and nothing downstream
(dashboard included) may invent a weighting this file does not define.
`visual_judge` stays `null` until a real review exists. A high automated
score proves only the checks tested; a beautiful page with a broken core
loop is a failed game with nice art, and both halves get said out loud.

## Per-pass record and summary

```
<output>/<label>-<game>-v3-track-<a|b>/
  summary.json                 initial/final/improvement, per-pass, checkpoints,
                               passes-to-acceptable, regression count, total
                               time/tokens, provenance, visual_judge: null
  <label>.checks.json          final pass, v2-shaped
  generation.json              final pass (+ generation_rest/_pacman/_hero.json)
  pass-N/<game>.html           raw response, prose/fences and all
  pass-N/<game>.desktop.png    1440x900
  pass-N/<game>.mobile.png     390x844
  pass-N/checks.json           checks, tokens, elapsed (generation/check/total),
                               diff stat vs previous pass, regressions, feedback
  pass-N/generation.json       request (screenshot bytes hashed), response, usage
  pass-N/feedback.json         passes >=2: what feedback was actually given
```

Screenshots use the v2 Playwright mechanism; if scripted play died before
taking one, the runner captures the initial page at both viewports so every
banked pass has both shots. A missing browser degrades to recorded `null`s,
not a crash.

## Run

Endpoint-agnostic: any OpenAI-compatible server, no hardcoded roster.
Defaults carry the v2 protocol (128K ctx, q4 KV, `--max-tokens 32768`,
reasoning budget 4096); temperature defaults to env `AIVA_ARCHIE_TEMP`, else
0 — pass the model's carried temp explicitly and quote it with the score.
**f16 and q4 KV runs are not comparable**; neither are different ctx.

```bash
# Track A, one game
python3 restaurant/restaurant_eval.py --track a \
  --base-url http://127.0.0.1:18080/v1 --model MODEL_ALIAS --quant IQ3_XXS \
  --label MODEL-128k-t07 --output results --temperature 0.7 \
  --ctx 131072 --kv q4 --exclusive-server

# Track B, vision model
python3 pacman/pacman_eval.py --track b --vision \
  --base-url http://127.0.0.1:18080/v1 --model MODEL_ALIAS --quant IQ3_XXS \
  --label MODEL-128k-t07 --output results --temperature 0.7 \
  --ctx 131072 --kv q4 --exclusive-server

# Same thing through the shared runner; --html re-checks one existing file
python3 webgame_eval.py --game hero --track a --html some.html \
  --label recheck --output results
```

Provenance recorded on every run: model, quant, endpoint, backend,
temperature, ctx, KV cache (f16/q4), harness level (`minimum`/`full`), suite
version, runner commit (git HEAD here, or `--runner-commit`), exclusive-
server flag, vision feedback. Fill them in honestly — `--quant` and
`--exclusive-server` cannot be detected from the endpoint.

Exit codes follow v2: 0 full automated pass, 1 banked but not full, 2
browser unavailable, nothing banked. Run directories must be fresh;
existing artifacts are never overwritten.

**Track A repeats (optional):** `--repeats N` runs N independent one-pass
runs into `repeat-1..N/` and writes `repeats_summary.json` with **playable
n/N and medians only — never the best run**. Track B has no repeats flag;
five passes is already the expensive track.

**Cost warning:** Track B is up to five generations plus five full scripted
browser plays per game, and the v2 scenarios have long waits built in
(restaurant day, pacman game-end up to 180s). Budget accordingly, run with
an exclusive server, and do not shorten `--max-passes` for a canonical run
(less than 5 is recorded and non-canonical).

## Human review flow

1. Open P1 and the final pass. Look at desktop and mobile screenshots, then
   **play both** — screenshots cannot prove the loop works or the art
   matches state.
2. Score [`RUBRIC.md`](RUBRIC.md) categories 1–5 with specific evidence,
   P1 and final separately. Blind to model/track where practical.
3. Copy [`human_review.example.json`](human_review.example.json) to
   `human_review.json` in the run folder and fill it in; leave a category
   `null` rather than guessing. `visual_judge` in the runner's files stays
   `null` — the review file is the record.
4. Add the row to [`RESULTS.md`](RESULTS.md) with automated and human
   subscores in their own columns.

## Limitations

- Scripted play inherits v2's limits: DOM contract only, no pixel checks;
  pacman `life_lost_on_ghost`/`game_ends` and restaurant patience are
  timing waits that can fail a slow-but-correct game; hero's route is pinned
  exactly. Human play is the gate, as in v2.
- Check names in Track B feedback tell a model *what* failed, by design;
  Track B therefore measures refinement with a test report, not unaided
  self-criticism. Pass 2's self-review is the closest unaided step and it
  still sees the P1 report.
- The refinement prompt carries the specification plus the whole previous
  HTML, untruncated (truncating code would corrupt the task). A very large
  game plus a 32K output budget can exceed a smaller ctx; the server error
  surfaces rather than being silently clipped. 128K is the protocol ctx.
- Vision feedback is one desktop screenshot of the previous pass — the
  scripted-play shot where one exists, else the initial page. No mobile or
  mid-game state shots are sent.
- No VRAM sampling (v2's Archie transport did it; v3's own transport records
  `vram: null`). TTFT, decode time, usage and elapsed are recorded.
- Early stop can end a run whose model had stopped editing but whose art a
  human would still call weak. That is a result, not a bug: the model chose
  to stop improving.
- Dashboard integration is a follow-up, not part of this suite; nothing here
  reads or writes dashboard selection files.

## Tests

```bash
python3 -m unittest discover -s benchmarks/aiva/aiva_webgame_eval/v3 -v
```

Mock endpoint and fake browser throughout: no GPU, network, or browser
required for the core tests.
