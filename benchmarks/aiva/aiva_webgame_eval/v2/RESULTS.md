# Restaurant sim eval — v2 result roster

Protocol: see [README.md](README.md) (v2: 32K ctx/output, reasoning cap 4096,
temp 0, medium effort; one run per model). 23 checks when the scenario runs
to completion; partial totals mark where the page stopped taking scripted
interaction (recorded partials read x/8, x/7, x/5). Folders: `results/<model>/`, rejects in
`reject/`.

| Model | Restaurant | VRAM | Elapsed | Notes |
|---|---|---|---|---|
| `inkling-2-mini-gsq-iqs3` 🔵 | 20 / 20, complete | 11.5 GB split | 12.4m | only full pass besides swift |
| `swift` 🟡 | 20 / 20, complete | ~12.2 GB | 14.7m | second full pass; verdict pending |
| `cyber-tiel` 🟡 | 3 / 8, partial | ~11 GB (1 GPU) | 7.5m | JS syntax slip kills interactivity; static shell OK |
| `occamy-ornith` 🟡 | 3 / 8, partial | ~11 GB (1 GPU) | 5.2m | same family failure: tables never render |
| `caveling-2-mini` 🟡 | 4 / 8, partial | ~18.4 GB split | 9.4m | best of the three; JS slip comes later |
| ~~`occamy-1.0-35b-apex-i-quality`~~ 🔴 (rejected) | 7 / 8, dies at seat-customer | ~10.8 GB | 5.6m | results in `reject/` |
| `agents-a1-35b` 🔵 | 6 / 8, dies at seat-customer | 10.9 GB split | 2.1m | `start_day` fails, then table click times out |
| ~~`occamy-1.0-35b-apex-i-miniplus-v2.1`~~ 🔴 | 6 / 7, dies at start-day | 15.1 GB split | 3.8m | results in `reject/` |
| ~~`occamy-1.0-35b-i1`~~ 🔴 | 5 / 8, tables disabled | ~11 GB | 3.7m | results in `reject/` |
| ~~`agents-a1-abliterated`~~ 🔴 | 4 / 5, dies early | 11.2 GB split | 2.2m | results in `reject/` |
| ~~`bonsai-2.5`~~ 🔴 | 3 / 5, dead before game start + JS bug | ~12.4 GB split | 11.1m | results in `reject/` |
