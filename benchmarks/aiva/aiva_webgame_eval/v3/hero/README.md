# Hero's Trial — Web-Game v3

Difficult tier. Tests number-gated path choice: power vs enemy levels, chest detours, gatekeeper, Bone King; layout, levels and combat pinned exactly in the prompt.

Protocol, tracks, feedback rules, scoring and limitations:
[../README.md](../README.md). Human rubric: [../RUBRIC.md](../RUBRIC.md)
(per-game evidence list at the end). Prompt: [PROMPT.md](PROMPT.md) — the v2
game unchanged, plus the v3 visual quality bar. Checks:
[hero_checks.py](hero_checks.py), copied from v2 with stable IDs and the
denominator fixed (**19 on every run**, completed or aborted);
`CRITICAL_CHECKS` there defines acceptable/playable.

```bash
python3 hero_eval.py --track a --base-url http://127.0.0.1:18080/v1 \
  --model MODEL_ALIAS --quant QUANT --label MODEL-128k-t07 \
  --output ../results --temperature 0.7 --ctx 131072 --kv q4 --exclusive-server
# Track B: --track b, plus --vision for a vision model
```

Results: [../RESULTS.md](../RESULTS.md). v2 numbers for this game live under
`../../v2/` and are not comparable.
