# Human or vision-judge rubric — Pac-Man maze game

Review the saved desktop/mobile screenshots AND play the generated HTML.
Score each category 1–5 (1 missing/broken, 3 adequate, 5 polished), giving
specific evidence. Report all category scores and their mean; do not invent
judge scores from static checks. Keep the automated pass fraction separate.

- 3D presentation: isometric depth, coherent perspective, readable maze —
  walls rise as 3D blocks, the floor recedes into depth, hero and ghosts
  read as 3D characters, and nothing important is hidden behind a wall.
- Maze design: original layout, not the classic Pac-Man maze; navigable
  and fair — reachable pellets, no sealed pockets, spawn corridor clear.
- Ghost AI: distinct behaviours, frightened mode, consistent — ghosts
  chase, flee when frightened, return to the house after being eaten.
- Playability: understandable objectives, satisfying eat/flee loop,
  controls responsive on keyboard and on-screen d-pad.
- Game feel: scoring, lives, feedback, game-over/victory — clear feedback
  on eating pellets, losing a life, winning, and losing.
- Responsiveness/accessibility: mobile layout, contrast, touch-sized
  direction buttons, keyboard controls.

A missing or unplayable core loop must be highlighted even if the page
looks beautiful. A high automated score establishes only the checks
actually tested, not visual quality, maze correctness, or general coding
ability. Victory (clearing every pellet) is rarely reached by the
scripted run — verify it by playing.

Record the review in `results/<label>/human_review.json` (see
`human_review.example.json` in the parent evals): reviewer, date,
per-category scores, mean, verdict (`pass`/`fail`), and notes with
evidence. Score keys follow this rubric's categories.
