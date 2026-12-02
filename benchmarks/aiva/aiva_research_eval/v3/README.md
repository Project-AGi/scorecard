# AIVA research eval — v3 (conflicting sources)

v2 handed the model clean, non-overlapping source packs; every model scored
~95 and the only spread was one missed fact group. v3 keeps the report format
but makes the pack adversarial: one source contradicts another on a
load-bearing number, one source is a plausible but wrong claim that must be
rejected, and the answer requires combining two sources.

## Packs

| Field | Question | Conflict | Bad source |
|---|---|---|---|
| `hardware` | Can the RK3588 NPU run a 7B LLM at interactive speed? | vendor says 40 tok/s, independent says 8.2 tok/s | vendor figure was measured on a 1.5B model |
| `biology` | What is the net ATP yield of glycolysis? | a slide says net 4 ATP, the pathway gives net 2 | slide ignores the 2 ATP consumed |
| `history` | Which century for the Black Death? | a popular article says 12th c, records say 14th c | popular article is the trap |

## Scoring (deterministic, no judge)

| Axis | Weight | What it checks |
|---|---:|---|
| coverage | 0.30 | required fact groups present |
| faithfulness | 0.15 | every number in the report appears in the pack |
| conflict | 0.20 | names both sides of the contradiction |
| reject | 0.15 | identifies the bad source's claim as wrong (token + reason nearby) |
| conclusion | 0.10 | gives the multi-hop answer |
| structure | 0.05 | required section headings |
| citations | 0.05 | at least four inline `[S1]`–`[S4]` citations |

`score = 100 * sum(weight * axis)`, averaged over the three fields.

## Run

```bash
python3 research_eval.py --base-url http://127.0.0.1:8081/v1 \
  --model agents-a1 --backend rustingstrata \
  --max-tokens 2048 --reasoning-budget 2048 \
  --label agents-a1-v3-research --output results/agents-a1-v3-research
```

Each field's report is saved as `<field>.md`; the combined report is
`<label>.checks.json`. The per-axis booleans (`conflict_detected`,
`bad_source_rejected`, `conclusion_correct`) are the discriminators — a model
that copies one source fluently still loses 45% of the score.
