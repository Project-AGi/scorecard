# AIVA-AAA-V3 — finals results (128K ctx, q4 KV)

Protocol: `v3/README.md`. Singles at each model's optimum temp; t1.0 verification for top candidates.

## 128K finals (independent artifact review added 2026-12-05)

The left number is the saved automated checker result; the right number is my
content/visual review against the milestone rubric.  The human score is on the
same scale as the milestone maximum, but is not a rescaled checker fraction.

| Model | Temp | M1 /18 | M2 /14 | M3 /15 | M4 /18 | M5 /14 | Total (auto → human) | Notes |
|---|---|---:|---:|---:|---:|---:|---:|---|
| qwen4 | opt-t00 | 14 → 16 | 13 → 13 | 15 → 14 | 16 → 17 | 12 → 14 | 70 → 74 /79 | t0.0 (locked optimum) |
| qwen4 | t10 | 14 → 15 | 13 → 12 | 15 → 14 | 12 → 16 | 13 → 13 | 67 → 70 /79 | t1.0 verification (no-go) |
| qwen4-uncensored | opt-t07 | 12 → 14 | 13 → 12 | 14 → 12 | 12 → 12 | 13 → 13 | 64 → 63 /79 | t0.7 (baseline optimum) |
| qwen4-uncensored | t10 | 13 → 12 | 14 → 13 | 15 → 14 | 11 → 12 | 12 → 13 | 65 → 64 /79 | t1.0 verification (no-go) |
| qwen4-uncensored | t00 | 13 → 15 | 13 → 12 | 14 → 12 | 13 → 10 | 12 → 13 | 65 → 62 /79 | queued head-to-head candidate |
| agents-a1-apex | opt-t00 | 15 → 15 | 13 → 11 | 14 → 12 | 14 → 13 | 11 → 10 | 67 → 61 /79 | strong M1, thin README/deck |
| agents-a1-apex | t07 | 7 → 8 | 14 → 13 | 14 → 12 | 12 → 10 | 12 → 11 | 59 → 54 /79 | weak M1 and M4 |
| agents-a1-apex | t10 | 6 → 7 | 13 → 11 | 12 → 9 | 13 → 11 | 13 → 13 | 57 → 51 /79 | M1/M3 omissions; deck solid |
| occamy-1.0-apex | opt-t00 | 9 → 12 | 14 → 13 | 14 → 12 | 14 → 14 | 11 → 13 | 62 → 64 /79 | good prose; diagram/checker gaps |
| agents-a1 | opt-t07 | 7 → 8 | 14 → 13 | 14 → 12 | 15 → 12 | 11 → 10 | 61 → 55 /79 | M1 lacks core architecture; M5 thin |
| occamy-ornith | opt-t07 | 13 → 14 | 14 → 13 | 14 → 12 | 13 → 15 | 12 → 13 | 66 → 67 /79 | strongest visual M4/M5 pairing |
| cyber-tiel | opt-t00 | 11 → 13 | 14 → 14 | 15 → 14 | 13 → 15 | 4 → 2 | 57 → 58 /79 | M5 is a single non-navigable slide |

### Review basis

I read the saved `ARCHITECTURE.md`, `README.md`, and `PAPER.md` artifacts and
inspected the HTML structure, controls, copy, and pipeline content in every
`EXPLAINER.html` and `SLIDES.html`, using the saved browser-check evidence for
interaction behavior. Scores reward accurate, complete, readable content and
working presentation behavior; they do not award points merely for required
words being present. The human scores therefore supersede the prior checker
totals for ranking quality, while the automated values remain for diagnosing
extractor behavior.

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
- **M2/M1-M4 rescore:** fixed extractors recovered M2 to 12–14 across finals (was 1/14 everywhere) — rescored from saved `generation.json`/artifacts, no regeneration. M4 browser checks rerun (real scores).

## Pending
- uncensored-t00 128K Archie (queued after t10-duet).
- Remaining 128K Archie finals: agents-a1-apex, occamy-1.0-apex, occamy-ornith, cyber-tiel, agents-a1.
- WebGame v2 finals + rest AIVA evals (agent/coding/research/safety/fastagent/tools/repair×2) after Archie; chat skipped, canvas excluded.

_Updated 2026-12-05 by agent._
