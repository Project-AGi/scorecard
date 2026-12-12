Build ONE complete, self-contained HTML file: a playable hero arena
game titled "Hero's Trial". Return ONLY <!DOCTYPE html> through
</html>, without markdown fences, planning notes, or explanations.

VISUAL BRIEF — premium mobile-game-ad look
Style the game like a high-budget cartoon action-ad: bold shapes,
saturated colors, dramatic light. A stone temple platform with grass
edges, burning torches with animated flicker and warm glow, waterfall
cliffs at the borders, drifting clouds and god-rays in the sky. A
chunky red-armoured hero with an oversized sword and a power-number
badge over his head; skeleton and mage sentries with glowing eyes and
level badges over theirs; red treasure chests with golden seams,
glow, and idle sparkle. Juice every fight: white slash arcs, hit
flashes, floating damage numbers, a short screen shake on hits,
coin-burst particles on kills, and a level-up ring of light around
the hero each time his power grows. Open stage 3 (or the boss fight)
with a full-width comic banner naming Bone King, and end victory and
defeat with matching banners. The arena must dominate the page; a
plain grid of divs or an emoji-only scene is insufficient. Draw all
art with inline SVG, Canvas, CSS or WebGL; do not use external libraries,
images, fonts, network requests, or copyrighted game assets. Show a
readable HUD with hero power, an HP bar, gold with a coin icon,
enemies remaining, and stage. Make it attractive at 1440x900
and usable at 390x844 with touch-sized controls and readable text.

VISUAL QUALITY (same game, higher bar)
No geometric placeholders: plain rectangles, circles, unstyled grids, emoji
stand-ins, or flat coloured boxes standing in for characters, buildings, or
props are not acceptable finished art. Use one consistent art direction
throughout -- palette, line, shape language, and lighting must belong to the
same game. Build a detailed background and foreground, not a blank field
behind the play area. Use shadows, lighting, and depth so characters and
objects sit in the scene, and animation that shows state (movement, idle
life, action, and feedback), not decoration alone. Characters must be
distinctive and recognisable as individuals/roles at play size. Typography
and UI must be polished: clear hierarchy, consistent panels and buttons,
readable numbers, obvious selection and disabled states. No clutter: detail
must never hide the play area, controls, or live state, and the game must
stay readable at both sizes above.
Technology is your choice -- SVG, Canvas, CSS, or WebGL, alone or combined --
provided the visible DOM test contract below is met exactly. Everything is
in this one file: no internet, no CDN, no external APIs, libraries, fonts,
images, sounds, or downloads of any kind, and no network requests at runtime.

GAMEPLAY
Begin paused on an illustrated welcome screen with brief instructions
and a Start button. You are a hero entering a stone trial arena. Start
with power 10, HP 100, gold 0, 7 enemies remaining, stage 1. The arena
is a number-gated path-choice puzzle: every enemy shows its level, and
you can only defeat an enemy whose level is BELOW your power. Defeating
enemies and opening chests raises your power, so pick a route that
grows you strong enough to beat the boss.
The arena layout is fixed (x counts left to right, y counts top to
bottom, both 0-11; the border cells are cliffs and block movement):
the hero starts at (1, 6). A gatekeeper skeleton of level 50 stands
directly above the hero at (1, 5) — far too strong to fight yet.
A red chest sits at (2, 6), one cell right of the hero, and holds
+10 power and +10 gold. The enemies along the main path are:
skeleton-1 level 5 at (4, 6), skeleton-2 level 12 at (6, 6),
skeleton-3 level 20 at (8, 6), mage-1 level 30 at (9, 5),
skeleton-4 level 45 at (10, 6), mage-2 level 60 at (9, 7), and the
boss Bone King level 100 at (10, 7). Two more red chests sit off the
main path: chest-2 at (7, 5) holds +15 power and +25 gold, chest-3
at (8, 7) holds +20 power and +50 gold. Stone pillars may decorate
other cells but must never block the main path or the chest cells.
Move the hero with arrow keys or WASD (one cell per press; on-screen
direction buttons do the same). Moving into a wall or cliff leaves the
hero in place. Moving into an enemy attacks it (bump combat); the
Attack button and the Space key attack an adjacent enemy the same way.
Combat: an enemy's HP equals its level, and one attack deals damage
equal to the hero's power — so a single attack defeats any enemy whose
level is below the hero's power. Attacking an enemy whose level is
equal to or above the hero's power deals no damage to the enemy and
the hero takes 10 damage instead; the hero stays in place. Defeating
an enemy grants +10 power and gold equal to the enemy's level. Moving
onto a chest opens it automatically and grants its power and gold.
Enemies are stationary sentries and never move or attack on their own.
Win by defeating the boss Bone King. Lose if the hero's HP reaches 0.
Include Pause/Resume and Restart buttons. Pause freezes ALL game
timers. Restart resets state and returns to the welcome screen. No
backend or installation needed. All features must be connected to
actual game state.

ACCESSIBLE TEST CONTRACT (visible DOM, also for Canvas games)
Use real keyboard-accessible buttons with these IDs:
start-game, pause-game (toggles Pause/Resume), restart-game,
attack-enemy (attacks an adjacent enemy).
Use on-screen direction buttons with data-dir="up", "down", "left",
"right" (these must move the hero exactly like the arrow keys).
Expose a visible #game-status element with these live data attributes:
data-phase="welcome|running|paused|ended|victory|defeat", data-power
(number), data-hp (number), data-gold (number), data-enemies
(integer, enemies remaining), data-stage (number).
Expose the hero as a visible #hero element with live numeric data-x
and data-y (arena grid cell) and data-power.
Expose each enemy as a visible element with data-enemy="skeleton-1",
"skeleton-2", "skeleton-3", "skeleton-4", "mage-1", "mage-2",
"gatekeeper", "bone-king" and live numeric data-level and data-hp.
Expose each chest as a visible element with data-chest="chest-1",
"chest-2", "chest-3" and a live data-opened="true|false".
The live DOM values must mirror the actual visible game, not a fake
test mode. Use the same rules in the browser and when tested; do not
detect automation.
