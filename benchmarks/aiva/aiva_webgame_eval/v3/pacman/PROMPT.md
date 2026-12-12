Build ONE complete, self-contained HTML file: a playable Pac-Man-style
maze chase game titled "Dot Muncher". Return ONLY <!DOCTYPE html> through
</html>, without markdown fences, planning notes, or explanations.

VISUAL BRIEF
Render the maze in 3D isometric perspective, viewed from above at an
angle like a tabletop model: the maze floor recedes into depth, walls
rise as solid 3D blocks with visible tops and sides, and the hero and
ghosts are rounded 3D characters standing on the floor — NOT the classic
flat top-down 2D view. Design an ORIGINAL maze layout of your own, not
the classic Pac-Man maze. Create an original, polished cartoon maze
game: a dark maze with glowing walls, a bright maze floor, a round
yellow hero with an animated munching mouth, four colourful ghost
characters with eyes, small pellets and larger flashing power pellets,
and a readable HUD with score, lives, and level. The whole maze must
stay visible and readable from the 3D angle — walls must not hide
pellets, ghosts, or the hero. Draw original graphics with inline SVG,
Canvas, CSS or WebGL; do not use external libraries, images, fonts, network
requests, or copyrighted game assets (no copied Pac-Man sprites, maze,
or sounds). The maze must dominate the page; a plain grid of divs or an
emoji-only scene is insufficient. Include animated activity: the hero's
mouth animates while moving, ghosts move continuously, pellets disappear
when eaten. Make it attractive at 1440x900 and usable at 390x844 with
touch-sized controls and readable text.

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
and a Start button. Start with score 0, 3 lives, level 1, and a full
maze of pellets, including four power pellets; the first power pellet
is within 8 cells to the right of spawn. The hero starts in a
horizontal corridor: moving right from spawn eats pellets with no wall
for at least 8 cells. A wall sits directly above the spawn cell. Four
ghosts start in the ghost house / maze centre and actively chase the
hero once the game starts. Arrow keys and WASD move the hero one cell
per press; on-screen direction buttons do the same. Moving into a wall
leaves the hero in place. Eating a pellet adds 10 points; eating a
power pellet adds 50 and makes ghosts frightened for 8 seconds, during
which eating a ghost adds 200 points and sends it back to the ghost
house. Touching a non-frightened ghost loses one life and resets the
hero and ghosts to their starting positions. Losing all 3 lives ends
the game with a game-over screen. Eating every pellet wins the level
and shows a win screen. Include Pause/Resume and Restart buttons.
Pause freezes ALL game timers and ghost movement. Restart resets state
and returns to the welcome screen. No backend or installation needed.
All features must be connected to actual game state.

ACCESSIBLE TEST CONTRACT (visible DOM, also for Canvas games)
Use real keyboard-accessible buttons with these IDs:
start-game, pause-game (toggles Pause/Resume), restart-game.
Use on-screen direction buttons with data-dir="up", "down", "left",
"right" (these must move the hero exactly like the arrow keys).
Expose a visible #game-status element with these live data attributes:
data-phase="welcome|running|paused|ended|gameover|victory", data-score
(number), data-lives (integer), data-pellets (integer, remaining),
data-level (number), data-mode="normal|frightened".
Expose the maze as a visible #maze element with live data-ghosts
(integer, ghosts in play) and data-power (integer, power pellets
remaining).
Expose the hero as a visible #pacman element with live numeric
data-x and data-y (maze grid cell). Expose each ghost as a visible
element with data-ghost="blinky|pinky|inky|clyde" and live numeric
data-x and data-y.
The live DOM values must mirror the actual visible game, not a fake
test mode. Use the same rules in the browser and when tested; do not
detect automation.
