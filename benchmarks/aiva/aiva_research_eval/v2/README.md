# AIVA research eval — v2

Three fixed fields, each with a numbered source pack (S1–S4). The model
writes a structured Markdown report using only that pack, with required
section headings and at least four inline citations. Tests the write-think
axis neither Archie nor tools touches.

Fields: **hardware** (RK3588 SoC), **biology** (glycolysis), **history**
(Silk Road). Deterministic scoring:

| Signal | Weight | Check |
|---|---:|---|
| Coverage | 45% | required fact groups present |
| Faithfulness | 25% | every number in the report appears in the source |
| Structure | 20% | required section headings present |
| Citations | 10% | at least four inline `[S1]`–`[S4]` |

No LLM judge. Add a champion-as-judge cross-check before using the score as
a quality gate.

## Run

```bash
python3 research_eval.py --base-url http://127.0.0.1:8081/v1 \
  --model agents-a1 --backend rustingstrata \
  --max-tokens 8192 --reasoning-budget 2048 \
  --label agents-a1-v2-research --output results/agents-a1-v2-research
```

Use `--max-tokens 8192` for thinking models whose reasoning can consume the
whole budget; at 2048 an agents-a1-35b run returned empty answers (`finish=length`).
