# AIVA-AAA-V3 — finals results (128K ctx, q4 KV)

Protocol: `v3/README.md`. Singles at each model's optimum temp; t1.0 verification for top candidates.
16K/archived rows live in `archive/RESULTS.md` — do not compare across ctx.

## 128K finals (rescored M1–M4 with fixed extractors; M5 unchanged)

| Model | Temp | M1 /18 | M2 /14 | M3 /15 | M4 /18 | M5 /14 | Total | Notes |
|---|---|---:|---:|---:|---:|---:|---:|---|
| qwen4 | opt-t00 | 14/18 | 13/14 | 15/15 | 16/18 | 12/14 | 70/79 | t0.0 (locked optimum) |
| qwen4 | t10 | 14/18 | 13/14 | 15/15 | 12/18 | 12/14 | 66/79 | t1.0 verification (no-go) |
| qwen4-uncensored | opt-t07 | 12/18 | 13/14 | 14/15 | 12/18 | 12/14 | 63/79 | t0.7 (baseline optimum) |
| qwen4-uncensored | t10 | 13/18 | 14/14 | 15/15 | 10/18 | 11/14 | 63/79 | t1.0 verification (no-go, M4/M5 regress) |

### Elapsed / VRAM peak (per milestone)

| Model | Temp | M1 | M2 | M3 | M4 | M5 |
|---|---|---:|---:|---:|---:|---:|
| qwen4 | opt-t00 | 152s 11680MiB | 112s 11698MiB | 180s 11751MiB | 289s 11867MiB | 283s 11904MiB |
| qwen4 | t10 | 175s 11852MiB | 141s 11869MiB | 217s 11731MiB | 339s 11589MiB | 305s 11554MiB |
| qwen4-uncensored | opt-t07 | 143s 11627MiB | 128s 11754MiB | 196s 11891MiB | 289s 11820MiB | 307s 11872MiB |
| qwen4-uncensored | t10 | 138s 11814MiB | 125s 11730MiB | 263s 11610MiB | 403s 11579MiB | 279s 11733MiB |

## Temp-sweep finding (2026-12-05)

- **qwen4:** t10 is a NO-GO. 66/79 vs 70/79 at t00; M4 drops 16→12, others tied. t00 stays optimum (official t1.0 claim not supported on this harness).
- **qwen4-uncensored:** t10 is a NO-GO vs t07. 63/79 tie on total but worse agentic shape (M4 10 vs 12, M5 11 vs 12, M4 403s) despite +1 on M1–M3. t07 stays baseline; t00 head-to-head queued to separate temp from censorship/quant (AD-Q4_K_M vs UD-Q4_K_XL confound noted).
- **M2/M1-M4 rescore:** fixed extractors recovered M2 to 12–14 across archive+finals (was 1/14 everywhere) — rescored from saved `generation.json`/artifacts, no regeneration. M4 browser checks rerun (real scores).

## Pending
- uncensored-t00 128K Archie (queued after t10-duet).
- Remaining 128K Archie finals: agents-a1-apex, occamy-1.0-apex, occamy-ornith, cyber-tiel, agents-a1.
- WebGame v2 finals + rest AIVA evals (agent/coding/research/safety/fastagent/tools/repair×2) after Archie; chat skipped, canvas excluded.

_Updated 2026-12-05 by agent._
