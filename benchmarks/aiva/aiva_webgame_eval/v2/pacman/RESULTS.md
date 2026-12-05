# Pac-Man maze game eval — v2 result roster

Protocol: see [README.md](README.md) (v2: 32K ctx/output, reasoning cap
4096, temp 0, medium effort; one run per model). 18 checks when the
scenario runs to completion; partial totals mark where scripted play
stopped. Folders: `results/<model>/`, rejects in `reject/`.

First runs 2026-12-05 (user test run; checks files in
`../results/inkling-gsq-iqs3-t00/` and `../results/swift-t00/`).

| Model | Pac-Man | VRAM | Elapsed | Notes |
|---|---|---|---|---|
| `inkling-gsq-iqs3` | 3 / 5 (t00) | | 465s | Crashed: no `#game-status` element; script died on first updateHUD |
| `swift` | 11 / 18 (t00) | | 902s | Maze defects (rows 19 wide vs W=17, spawn corridor 5 cells not 8, no wall above spawn, no power pellet within 8 right) + ghosts trapped in house |
