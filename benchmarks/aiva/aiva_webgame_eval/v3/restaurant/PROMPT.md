Build ONE complete, self-contained HTML file: a playable restaurant-management
web game titled "Little Olive Bistro". Return ONLY <!DOCTYPE html> through
</html>, without markdown fences, planning notes, or explanations.

VISUAL BRIEF
Create an original, polished cozy cartoon restaurant, inspired by a cutaway
isometric Mediterranean bistro: warm stucco walls, terracotta trim, tiled floor,
wooden counters, kitchen equipment, leafy plants, cloth-covered dining tables,
chairs, expressive little customers, chef/server characters, plates and food.
Use a coherent illustrated style, soft shadows, inviting warm colors and a
readable HUD. The restaurant scene must dominate the page; a plain dashboard,
emoji-only scene or collection of cards is insufficient. Draw original graphics
with inline SVG, Canvas, CSS or WebGL; do not use external libraries, images, fonts,
network requests, or copyrighted game assets. Include animated activity and
visible customer states/order bubbles. Make it attractive at 1440x900 and usable
at 390x844 with touch-sized controls and readable text.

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
Begin paused on an illustrated welcome screen with brief instructions and a
Start day button. Start with cash 100, day 1, zero served/lost customers.
Have at least four selectable dining tables and three illustrated menu dishes
(soup, pasta, salad), each with a different price and cooking time (2–5 seconds).
One waiting customer is available immediately upon starting. More arrive over
time. Selecting a free table seats the next waiting customer and shows their
order. Choosing the matching dish starts cooking. Once ready, the Serve button
serves that selected table. The customer then eats, pays and leaves; payment
increases cash and served count and frees the table. Wrong dishes must not
satisfy an order, and invalid actions must not give free money.
Show customer patience decreasing while waiting/seated before being served,
starting at 30 seconds. Customers who run out of patience leave, increasing
lost count and reducing reputation. Correct service improves reputation. Let a day run for 90 seconds
and show a useful end-of-day summary. Include Pause/Resume and Restart buttons.
Pause freezes ALL game timers. Restart resets state and returns to the welcome
screen. No backend or installation needed. Keep a full successful service cycle
under 15 real seconds. All features must be connected to actual game state.

ACCESSIBLE TEST CONTRACT (visible DOM, also for Canvas games)
Use real keyboard-accessible buttons with these IDs:
start-day, pause-game (toggles Pause/Resume), restart-game, serve-order.
Use four or more table buttons with data-table="1", "2", "3", "4", etc.
Use menu buttons with data-dish="soup", "pasta", "salad".
Choosing a table selects it AND seats a waiting customer if it is free.
Expose a visible #game-status element with these live data attributes:
data-phase="welcome|running|paused|ended", data-cash (number), data-day (number),
data-served (integer), data-lost (integer), data-clock (elapsed seconds),
data-reputation (number), data-waiting (integer).
Every table button must show its state and have live data-state="free|ordered|
cooking|ready|eating" (without newlines), data-order="soup|pasta|salad|"
and numeric data-patience (remaining seconds; 0 for an empty table).
The live DOM values must mirror the actual visible game, not a fake test mode.
Use the same rules in the browser and when tested; do not detect automation.
