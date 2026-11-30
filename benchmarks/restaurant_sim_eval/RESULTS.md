# Restaurant Sim Eval — Results

Playable single-file restaurant game, 7-9 automated checks. Full protocol in
[README.md](README.md). Raw data in `results/<label>/`.

## Results (32K context, 32K output cap, reasoning cap 4096, temp 0, medium effort)

Ranked best → worst:

| Rank | Model | Checks | Finish | Elapsed | Comp tokens | VRAM peak (G0/G1) | PNG | Notes |
|---:|---|---:|---|---:|---:|---:|---|---|
| 1 | inkling-2-mini | 18/19 | stop | 612s | 21,185 | 10.6 / 7.5 GB | desktop + ended | Best by far. Game works (seat, cook, serve, pay, pause, resume). Only restart button timed out in test harness. |
| 2 | occamy-apex | 7/9 | stop | 236s | 20,645 | 11.3 / 11.5 GB | desktop | Most raw checks but JS bug (`cANVAS_H is not defined`). Scenario crashed. |
| 3 | occamy-i1 | 6/7 | stop | 238s | 24,544 | 11.0 / 11.7 GB | none | Game actually works (verified manually: seat, pause, resume). Test harness bug (`#start-day` vs `#start-day-welcome`). No PNG (crashed before screenshot). |
| 4 | bonsai-2.5 | 7/8 | stop | 582s | — (llama.cpp) | 6.7 / 5.1 GB | desktop | Clean finish, 7/8 checks. No JS errors. Desktop screenshot. Scenario crashed (button timeout). |
| 5 | ornith-1.5-35b-a3b-heretic | 5/7 | stop | 164s | 18,517 | 8.4 / 9.1 GB | none | Clean finish, no JS errors, but can't start game (button timeout). Fast. |
| 6 | agents-a1-abliterated-35b | 4/8 | stop | 116s | 8,899 | 5.9 / 5.8 GB | desktop | JS null error (`Cannot read properties of null`). Fewest tokens, fastest, but broken. |
| 7 | joyfox-qwen3.6-35b-a3b-rp | 3/8 | length (truncated) | 259–286s | 24,576–31,976 | 11.5–11.6 / 11.5 GB | desktop | Always truncates. `startDay is not defined`. More tokens (32K) made it worse. |

Notes: No model produced a fully working game in one shot. Inkling is the clear winner (18/19, clean finish, desktop+ended screenshots). Occamy i1's game is actually playable but the test harness couldn't auto-click the right button. Occamy apex has the most checks (7/9) but a real JS bug. JoyFox truncates regardless of token budget. Bonsai (7/8) is second-best after inkling — clean finish, desktop screenshot. Swift not yet tested.

Notes: No model produced a fully working game in one shot. Inkling is the clear winner (18/19, clean finish, desktop+ended screenshots). Occamy i1's game is actually playable but the test harness couldn't auto-click the right button. Occamy apex has the most checks (7/9) but a real JS bug. JoyFox truncates regardless of token budget.

### JoyFox 24K run (max_tokens 24576)

| Checks | Finish | Elapsed | Comp tokens | VRAM peak (G0/G1) | PNG |
|---:|---|---:|---:|---:|---|
| 3/8 | length (truncated) | 259s | 24,576 | 11.6 / 11.5 GB | desktop |

Notes: Same failure as 32K run. `startDay is not defined`. Truncated at token cap.