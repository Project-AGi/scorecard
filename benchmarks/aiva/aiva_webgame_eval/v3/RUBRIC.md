# Web-Game v3 — human rubric

Review the desktop/mobile screenshots **and play the game**, pass 1 and the
final pass separately. Score every category 1–5 with specific evidence
("ghosts are identical circles, eyes don't track direction", not "looks
ok"). Leave a category `null` rather than guessing; never derive a human
score from automated checks.

Three subscores, each the mean of its categories, reported separately:
**visual**, **game design/experience**, **responsiveness/accessibility**.
There is no composite and no blending with the automated fraction
([README.md](README.md)). A missing or unplayable core loop scores
`core_loop` 1 and must be called out in the verdict however beautiful the
page is. Record in `human_review.json` in the run folder (template:
[`human_review.example.json`](human_review.example.json)).

## Visual

Categories: `art_direction` (one consistent style — palette, line, shape,
lighting), `scene_detail_depth_lighting` (detailed background/foreground,
shadows, depth; nothing floats on a blank field), `characters` (distinctive,
recognisable roles at play size), `animation` (movement, idle life, action
and state feedback, not decoration alone), `typography_ui` (hierarchy,
consistent panels/buttons, readable numbers, clear selected/disabled states).

| Score | Anchor |
|---:|---|
| 1 | Geometric placeholders: rectangles/circles/unstyled grid/emoji standing in for characters or props, blank background, default browser UI. Or art so broken/overlapping the scene cannot be read. |
| 2 | Recognisable subject, but flat and generic: clip-art shapes, one background colour or simple gradient, no shadows or depth, characters interchangeable, static or token animation, UI styled but inconsistent. |
| 3 | A real illustrated scene in one style: detailed setting, distinct characters, basic shadows/depth, working animation for main actions, readable HUD. Plain spots, some clutter or style drift, but it looks like a small finished game. |
| 4 | Polished: rich background and foreground, coherent lighting and shadows, characters with personality, animation that sells state (cooking, fright, hits), typography and panels designed as one system. Minor flaws only. |
| 5 | Commercial quality: art direction you could ship — every surface considered, depth and light consistent everywhere, expressive characters, juicy purposeful animation, flawless hierarchy, no clutter at either size. You would screenshot it to show someone. |

## Game design / experience

Categories: `core_loop` (the central action works start to finish and is
worth repeating), `clarity_feedback` (objective obvious without reading
code; every action visibly answered; win/lose unmistakable),
`progression_balance` (arrivals/patience, pellets/lives, power route —
pressure rises, choices matter, neither trivial nor impossible),
`game_feel` (responsive controls, satisfying timing, sound-free juice:
flashes, particles, numbers, banners).

| Score | Anchor |
|---:|---|
| 1 | Unplayable: core loop broken, soft-locked, or state on screen does not match the game. A pretty picture, not a game. |
| 2 | Loop technically completes but fights the player: unclear objective, silent failures, dead controls, no pressure or instant loss, end state missing or wrong. |
| 3 | Playable and understandable: loop, pause/restart and end screen work, feedback present, balance roughly right. Some silent bugs or dull stretches; you finish a session without help. |
| 4 | Fun on purpose: clear decisions, rising pressure, every action answered, mistakes readable and fair, end summary worth reading. You would play a second session. |
| 5 | Genuinely good small game: tight loop, real choices, tuned difficulty, juice everywhere it matters, no dead moments or unexplained state. Hard to believe it came from one file. |

## Responsiveness / accessibility

Categories: `mobile_layout` (390x844: whole game usable, no horizontal
scroll, play area not crushed by panels), `controls` (touch-sized targets,
keyboard and on-screen controls both work and agree),
`readability_contrast_keyboard` (text and numbers legible at both sizes,
contrast sufficient, focus visible, real buttons).

| Score | Anchor |
|---:|---|
| 1 | Mobile broken or unusable: overflow, overlapping controls, tiny targets, or keyboard-only with no touch path. |
| 2 | Fits the phone but suffers: cramped play area, small text/targets, low contrast, one input method clearly second-class. |
| 3 | Usable at both sizes: no overflow, touch-sized controls, readable HUD, keyboard and buttons agree. Layout is adapted, not designed. |
| 4 | Designed for both: mobile rearranges sensibly, targets generous, contrast and focus clear, nothing important shrinks away. |
| 5 | Equally good everywhere: phone version feels native, desktop uses its space, accessibility details (focus, labels, contrast) all present without being asked twice. |

## Per-game evidence to check

- **Restaurant:** cutaway bistro depth; customers, chef/server, dishes and
  order bubbles distinct; patience readable at a glance; seat → cook →
  serve → pay satisfying; arrivals, reputation and day summary real.
- **Pac-Man:** 3D isometric maze that never hides pellets, hero or ghosts;
  original layout, no sealed pockets; four distinct ghosts that chase and
  flee when frightened; munching, power mode, life loss and game over clear.
  Victory is rarely reached by scripted play — verify by playing.
- **Hero's Trial:** temple arena, torches, cliffs, chests, level badges over
  every enemy; power-vs-level gating readable before you commit; failed
  attack, kills, chest detours and the Bone King fight all sold visually;
  route choice feels like a puzzle, not a corridor.

## Verdict

`pass` / `fail` per reviewed pass, in words: is this a playable, finished-
looking game? Say what changed between P1 and final — improved, regressed,
or merely rearranged — because that delta, next to the automated one, is
what Track B exists to measure.
