# Web-Game eval v3 — result roster

Protocol: [README.md](README.md). **No runs yet.** v3 is not comparable with
v1/v2, the three games are never merged, and automated and human subscores
stay in their own columns (no composite). Denominators are constant:
restaurant 24, pacman 19, hero 19. Raw data in
`results/<label>-<game>-v3-track-<a|b>/`; quote temp, ctx, KV cache and
vision feedback with every row, and never rank `score_banked: false` runs.

## Track A — one-pass

| Model (quant) | Temp / ctx / KV | Game | Automated | Visual /5 | Design /5 | Resp. /5 | Time | Notes |
|---|---|---|---:|---:|---:|---:|---:|---|

Repeats, where run: playable n/N and median automated only — never best-of-N.

| Model (quant) | Game | Repeats | Playable | Median automated | Median time | Notes |
|---|---|---:|---:|---:|---:|---|

## Track B — autonomous refinement (max 5 passes)

| Model (quant) | Temp / ctx / KV | Vision | Game | P1 → final automated | Passes (to acceptable) | Regressions | Visual P1 → final | Design P1 → final | Resp. P1 → final | Total time / tokens | Notes |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|

Human columns stay empty until a real review exists in the run folder's
`human_review.json`; `visual_judge` is `null` in runner output by design.
