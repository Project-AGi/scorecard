# Human or vision-judge rubric — Hero's Trial

Review the saved desktop/mobile screenshots AND play the generated HTML.
Score each category 1–5 (1 missing/broken, 3 adequate, 5 polished), giving
specific evidence. Report all category scores and their mean; do not invent
judge scores from static checks. Keep the automated pass fraction separate.

- World presentation: isometric stone arena, torches, cliffs, chests —
  a readable 12x12 stone temple platform with grass edges, torches,
  waterfall cliffs at the borders, red chests, and level badges over
  every enemy.
- Combat and level gating: power vs level, failed attacks, boss —
  enemies show their level, a weaker enemy falls in one hit, attacking
  a stronger enemy deals no damage and costs the hero 10 HP, and the
  Bone King at level 100 is the final fight.
- Progression and path choice: kills, chests, route — defeating enemies
  (+10 power) and opening chests (+10/+15/+20 power) visibly raises
  hero power, the gatekeeper blocks the early route, and the chest
  detours are the way to grow strong enough for the boss.
- Playability: understandable objectives, satisfying fight-and-grow
  loop, controls responsive on keyboard and on-screen d-pad, and the
  bump attack and Attack button both work.
- Game feel: scoring, feedback, win/lose — clear feedback on kills,
  chest openings, failed attacks, victory over the boss, and defeat
  at 0 HP.
- Ad-style art direction: cartoon-action-ad look — chunky hero with
  oversized sword, glowing enemy eyes and level badges, torch flicker
  and glow, chests with golden glow and sparkle, slash arcs, hit
  flashes, floating damage numbers, screen shake, kill coin-bursts,
  level-up light ring, and comic banners for the boss and victory.
  Static flat shapes with no light, glow, or combat effects score low
  even if the layout is correct.
- Responsiveness/accessibility: mobile layout, contrast, touch-sized
  direction buttons, keyboard controls.

A missing or unplayable core loop must be highlighted even if the page
looks beautiful. A high automated score establishes only the checks
actually tested, not visual quality, combat correctness, or general
coding ability. Victory (defeating the Bone King) is reached by the
scripted run — verify it by playing.

Record the review in `results/<label>/human_review.json` (see
`human_review.example.json` in the parent evals): reviewer, date,
per-category scores, mean, verdict (`pass`/`fail`), and notes with
evidence. Score keys follow this rubric's categories.
