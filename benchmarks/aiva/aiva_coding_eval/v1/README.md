# AIVA coding eval — v1 (multi-language agentic repair)

Tests whether a model can work a real (small) repo in **Python, JavaScript,
C++ and C#** — the languages in our projects. Single-shot page builders
(Archie, web-game) can't show this; here the model gets shell/file tools,
20 turns, and must make failing suites green.

## Seeded repo (all defects fail at baseline)

| Track | Verify command | Seeded defects |
|---|---|---|
| `py/` | `python3 test_rates.py` (stdlib) | half-up rounding; `<=` tier boundary |
| `js/` | `node run_tests.js` (`node:assert`) | lexicographic `sort()`; string `+` concat |
| `cpp/` | `make test` (g++ `-Wall`, asserts) | integer division; inclusive-`hi` off-by-one |
| `cs/` | `dotnet run` (self-test `Main`) | integer division; empty-input guard |

`cs/` reports **skipped** when no dotnet SDK is present and leaves the
denominator (score is over completed tracks).

## Run

```bash
python3 coding_eval.py --base-url http://127.0.0.1:8080/v1 \
  --model cyber-tiel --backend rustingstrata \
  --label cyber-tiel-v1-coding --output results/cyber-tiel-v1-coding
# hinted: same seed, hints injected
python3 coding_eval.py ... --label cyber-tiel-v1-coding-hinted \
  --output results/cyber-tiel-v1-coding-hinted --hints auto
```

Outputs: `<label>.checks.json` + `repo/` (final files). Serves from the
model's MAX preset at ctx 16384; reasoning budget 4096, max_tokens 8192.

## Scoring

Per-track build+tests green; `score_pct` over non-skipped tracks;
`regressions` (green→red, must stay empty); `turns_used`, `tool_calls`,
`tokens_per_track` (total prompt+completion ÷ tracks fixed — the efficiency
number that compares against single-shot suites).
