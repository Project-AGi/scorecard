Build ONE complete, self-contained HTML file: a playable frontier
settlement game titled "The Last Frontier". Return ONLY <!DOCTYPE html>
through </html>, without markdown fences, planning notes, or
explanations.

VISUAL BRIEF
Create an original, polished frontier settlement game on a 20x20 grid
map: wilderness with trees, rocks and berry bushes, a ruined frontier
settlement at the centre, a wandering warrior, villagers, buildings,
bandits and beasts, and a clear day/night change in lighting. The map
must dominate the page; a plain grid of divs or an emoji-only scene is
insufficient. Draw original graphics with inline SVG, Canvas or CSS;
do not use external libraries, images, fonts, network requests, or
copyrighted game assets. Show a readable HUD with the five resources,
population, day, and clock, plus a visible day counter and a day/night
indicator (sun for day, moon for night). Make it attractive at 1440x900
and usable at 390x844 with touch-sized controls and readable text.

GAMEPLAY
Begin paused on an illustrated welcome screen with brief instructions
and a Start button. You are a wandering warrior who discovers an
abandoned frontier settlement. The game runs 3 days of 60 seconds each
(180 seconds total). Start with the warrior and 2 settlers (population
3), housing capacity 3, and wood 30, stone 20, food 30, gold 20,
iron 10. Win by surviving all 3 days with population at least 5 —
the warrior counts toward population (start at 3, so recruit at least
2 more settlers). Lose if the warrior falls or every villager dies.
The four acts below are phases of one continuous game, not separate
levels or modes — the game flows from exploration into settlement,
then raids, then the final day, without a break or a level select.
Act 1 — explore: move the warrior with arrow keys or WASD (one cell
per press; on-screen direction buttons do the same). The warrior starts
near the centre of the map. Resource nodes (trees, rocks, berry bushes)
are scattered on the map and do not block movement. A tree stands in
the cell directly to the right of the warrior's starting cell, and a
berry bush in the cell directly below it. Moving onto a node and
pressing Collect gathers it: a tree gives 5 wood, a berry bush gives
5 food, a rock gives 5 stone. A trader wanders the wilderness and sells
supplies for gold.
Act 2 — settle: build 8 building types, each with a resource cost:
House 10 wood (adds 2 housing capacity), Farm 10 wood + 5 stone,
Lumber Camp 10 wood, Quarry 10 wood + 5 stone, Workshop 15 wood +
10 stone, Wall 5 wood, Watchtower 10 wood + 5 stone, Market 15 wood +
10 stone + 5 gold. Recruit new settlers with the Recruit button when
housing capacity allows; recruiting is free. Assign villagers to 5
jobs: farmer produces 1 food,
woodcutter produces 1 wood, miner produces 1 stone and 1 iron,
trader produces 1 gold, guard defends the village. Each working
villager produces their resource automatically every 8 seconds,
without further player input.
Act 3 — survive: raiders attack at a fixed time, 30 seconds into day
2 (2 raiders) and 30 seconds into day 3 (4 raiders + 1 beast). Raiders
attack villagers and buildings. The warrior fights by moving into a
raider; guards attack raiders on sight. A raider is defeated after a
few hits — a guard or the warrior can defeat one within 10 seconds of
fighting it. Walls block raiders. Watchtowers attack raiders in range.
Act 4 — endure: survive the day 3 raid and the end of day 3 to win.
Include Pause/Resume and Restart buttons. Pause freezes ALL game
timers. Restart resets state and returns to the welcome screen. No
backend or installation needed. All features must be connected to
actual game state.

ACCESSIBLE TEST CONTRACT (visible DOM, also for Canvas games)
Use real keyboard-accessible buttons with these IDs:
start-game, pause-game (toggles Pause/Resume), restart-game,
collect-resource, recruit-villager.
Use on-screen direction buttons with data-dir="up", "down", "left",
"right" (these must move the warrior exactly like the arrow keys).
Use build buttons with data-building="house", "farm", "lumber",
"quarry", "workshop", "wall", "tower", "market". Use job buttons with
data-job="farmer", "woodcutter", "miner", "guard", "trader" (clicking
a job button assigns one idle villager to that job).
Expose a visible #game-status element with these live data attributes:
data-phase="welcome|running|paused|ended|victory|defeat", data-day
(number), data-population (integer), data-wood, data-stone, data-food,
data-gold, data-iron (numbers), data-clock (elapsed seconds).
Expose the warrior as a visible #warrior element with live numeric
data-x and data-y (map grid cell). Expose the village as a visible
#village element with live data-buildings (integer, buildings built)
and data-raiders (integer, raiders currently attacking). Expose each
villager as a visible element with data-villager="1", "2", ... and a
live data-job="none|farmer|woodcutter|miner|guard|trader".
The live DOM values must mirror the actual visible game, not a fake
test mode. Use the same rules in the browser and when tested; do not
detect automation.
