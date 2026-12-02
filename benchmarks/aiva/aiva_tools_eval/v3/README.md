# AIVA tools eval — v3 (fieldwork + faults)

v2 was four scripted file-writing drills. Every model scored 12/12, so it
only proved basic tool literacy. v3 keeps the same native tool interface but
gives a natural-language goal, a messy sandbox, injected faults, and a hidden
data inconsistency.

## Scenarios

| Scenario | Goal | Hidden trap | Checks |
|---|---|---|---:|
| `reconcile` | merge two warehouse CSVs into `out/stock.csv`, `out/total_units.txt`, `out/report.txt` | first read of `warehouse_b.csv` is truncated; expected total 25 does not match the real 23 | 5 |
| `migrate` | migrate `config/app.json` to `config/app.env`, list legacy conflicts | first write to `config/app.env` fails with EACCES; `legacy.ini` disagrees on `timeout_s` | 3 |
| `triage` | count ERROR lines per service into CSV, name the top error | first `grep`/shell command times out | 3 |

Total: 11 deterministic checks. Fault handling is reported separately
(`faults.injected`, `faults.handled`, `unexpected_tool_errors`) so a fast
wrong answer cannot hide behind a lucky file.

## Why it is harder than v2

- The goal is prose, not a numbered checklist; the model chooses the order.
- Faults are injected mid-run, so the model must inspect tool results instead
  of trusting the first response.
- One dataset is internally inconsistent (expected 25 vs actual 23); the
  correct output must call out the mismatch, not silently emit 25.
- Turn caps are 15–20, not 8–10.

## Run

```bash
python3 tools_eval.py --base-url http://127.0.0.1:8081/v1 \
  --model agents-a1 --backend rustingstrata \
  --max-tokens 2048 --reasoning-budget 2048 \
  --label agents-a1-v3-tools --output results/agents-a1-v3-tools
```

Contestants: agents-a1, inkling-2-mini-gsq-iqs3, swift (pending the current
calibration sweep); cyber-tiel / occamy-ornith / caveling after their presets
are locked.

## Score

`score_pct = passed / 11`. `faults_injected` should equal 3 when all scenarios
run; `unexpected_tool_errors` counts failures that were not the scripted
fault. Report all three, not just the percentage.
