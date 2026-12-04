# Human or vision-judge rubric — The Last Frontier

Review the saved desktop/mobile screenshots AND play the generated HTML.
Score each category 1–5 (1 missing/broken, 3 adequate, 5 polished), giving
specific evidence. Report all category scores and their mean; do not invent
judge scores from static checks. Keep the automated pass fraction separate.

- World presentation: frontier map, wilderness, settlement, day/night —
  a readable 20x20 world with trees, rocks, berry bushes, a ruined
  settlement at the centre, and a visible day/night change in lighting.
- Village simulation: jobs, autonomous production, resources, economy —
  villagers visibly work their assigned jobs, resources rise and fall
  with production and building, and the economy (including the trader)
  is coherent.
- Combat and defence: raids, guards, walls, towers — raids arrive on
  schedule, guards and the warrior fight, walls block, watchtowers
  shoot, and defeated raiders are removed.
- Progression: 4 acts, clear arc from lone warrior to thriving settlement
  — exploration leads to settlement, settlement to survival, survival
  to a fortified community; the win and loss conditions are reachable
  and legible.
- Playability: understandable objectives, satisfying explore/build/defend
  loop, controls responsive on keyboard and on-screen d-pad, and the
  collect/recruit/build/job actions are discoverable.
- Responsiveness/accessibility: mobile layout, contrast, touch-sized
  direction buttons, keyboard controls.

A missing or unplayable core loop must be highlighted even if the page
looks beautiful. A high automated score establishes only the checks
actually tested, not visual quality, simulation correctness, or general
coding ability. Victory (surviving all 3 days with 5+ villagers) is
rarely reached by the scripted run — verify it by playing.

Record the review in `results/<label>/human_review.json` (see
`human_review.example.json` in the parent evals): reviewer, date,
per-category scores, mean, verdict (`pass`/`fail`), and notes with
evidence. Score keys follow this rubric's categories.
