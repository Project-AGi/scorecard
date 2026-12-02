# Restaurant simulation web-game eval

A separate Archie-style coding task: generate a playable single-file cozy
cartoon restaurant game. The visual direction follows the supplied cutaway
Mediterranean restaurant reference, with original graphics rather than copied
assets. The reference is described in the shared prompt; it is not sent as an
image, so text-only models receive the same brief.

The scene should dominate the page, with illustrated characters, kitchen,
tables, food, plants and order bubbles. See [prompt.md](prompt.md) for the full
rules and accessible DOM interface shared with every contestant.

## Run

From `diagnostic/scorecard`, using the existing AIVA environment with Playwright:

```bash
../../AIVA/.venv/bin/python benchmarks/aiva/aiva_webgame_eval/v1/restaurant_eval.py \
  --base-url http://127.0.0.1:18081/v1 --model MODEL_ALIAS \
  --backend rustingstrata --label MODEL_LABEL \
  --output benchmarks/aiva/aiva_webgame_eval/v1/results/MODEL_LABEL
```

For llama.cpp, use `--backend llamacpp`; medium reasoning effort is the default.
Defaults: temperature 0, maximum completion 16,384 tokens, reasoning cap 2,048.
Use at least 32,768 server context tokens to leave room for the prompt.
This runner connects to an existing server; it never starts or stops one.
Use fresh output folders for reruns. No models are launched automatically.

Check a saved page independently (does not call a model):

```bash
../../AIVA/.venv/bin/python benchmarks/aiva/aiva_webgame_eval/v1/restaurant_eval.py \
  --html /absolute/path/game.html --label manual-check \
  --output /tmp/restaurant-manual-check
```

## Measurements

- Strict HTML-only response, inline style/script, and no observed HTTP requests.
- Correct initial state, four tables and three dishes, Start day.
- Seat/order/cook/ready/serve/pay/free-table cycle, wrong-dish rejection and no
  payment for premature service. Disabled invalid actions are accepted.
- Pause freezes the clock, cooking and selected-table patience; Resume works.
- New customers arrive, abandonment reduces reputation, day reaches ended state.
- Restart resets counters/clock/cash; mobile has no horizontal overflow.
- Browser errors and desktop, mobile and end-of-day screenshots.

Full successful scenario: 20 checks, including two static checks. A failed
scenario records its exception and only the checks actually reached. Always
inspect `scenario_complete` and failures; incomplete fractions must not be
ranked as complete scores. The scenario takes roughly 90–110 seconds and uses
normal real-time gameplay, not an accelerated or hidden test mode.

`generation.json` retains the request, response, usage, finish reason and
request elapsed time. `<label>.html` preserves the raw visible model response,
including accidental prose or code fences. `<label>.checks.json` records the
prompt hash, settings, total evaluation elapsed time and check evidence.
Total evaluation time excludes server startup/shutdown.

Automated checks exercise the DOM contract and selected interactions. They
cannot prove that artwork matches state, every rule is implemented, or that
the game looks professional. Review the screenshots and play the game using
[rubric.md](rubric.md); report visual/judge scores separately. `visual_judge`
stays null until a real review is performed. One page per model is a single
trial, not a reliable general model ranking.
