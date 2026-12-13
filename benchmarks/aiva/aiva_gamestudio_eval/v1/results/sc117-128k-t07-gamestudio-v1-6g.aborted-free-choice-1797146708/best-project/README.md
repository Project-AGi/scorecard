# Slingshot Salvage

A physics puzzle-arcade game for Godot 4: pilot a low-thrust salvage probe through
chained gravity wells, sling around planets and black holes, chain-capture drifting
salvage, and thread the extraction gate before your fuel and hulls run out.

Everything in this project is generated at runtime from primitives, materials and
synthesized audio. There are no downloaded or hand-painted assets.

## How to run

1. Install Godot 4.x (4.2 or newer recommended).
2. Open the project folder (the directory containing `project.godot`) in the Godot
   Project Manager, or run:
   `godot --path .`
3. The main scene is `Assets/Scenes/Main.tscn`. It attaches `Assets/Scripts/main.gd`,
   whose `_ready()` calls `SceneBuilder.build()` to construct the entire game
   procedurally. Press F5 (Play) to start.

Headless smoke test (optional):

`godot --headless --path . --script res://tests/smoke.gd`

## Core loop

- Each level drops you into a star system with gravity wells, drifting salvage and an
  extraction gate.
- Gravity does most of the work. Your thruster is a scarce resource.
- Collect salvage to charge the gate. Chain pickups quickly to build a combo
  multiplier. Thread the gate with fuel to spare to clear the level.
- Crash (planet impact, black hole, or leaving the survey zone) costs one hull.
- Lose all hulls and the run ends. Clear all five sectors to win the campaign.

## Controls

| Action | Key(s) |
| --- | --- |
| Rotate probe | `A` / `D` or `Left` / `Right` arrows |
| Thrust (burn fuel) | `W` / `Up` or `Space` (hold) |
| Retro-brake (burn fuel) | `S` / `Down` (hold) |
| Toggle orbit prediction | `Tab` |
| Restart level | `R` |
| Pause / resume | `Esc` or `P` |
| Mute / unmute | `M` |
| Confirm / select in menus | `Enter` or `Space` |
| Cancel (back) | `Esc` |

Mouse is optional: in menus, click buttons with the left mouse button.

## States

- **Start / title menu** - New Run, Continue (if a save exists), Settings, quit.
- **Playing** - the simulation, HUD, pause overlay.
- **Paused** - resume, restart level, settings, back to title.
- **Level complete** - score tally, star rating, continue to next sector.
- **Run over (lose)** - total score, high score, back to title.
- **Campaign complete (win)** - victory tally, back to title.

## Scoring

- Salvage pickup: `100 x combo multiplier` (combo builds while you chain pickups
  inside the chain window, cap x8).
- Fuel efficiency bonus on level clear: remaining fuel x 10.
- Gate bonus: 500.
- Star rating per level from the level's score threshold.
- Total run score is saved as a local high score.

## Settings and save

Settings (volume, difficulty, screen shake, reduced motion, colorblind palette,
show orbit prediction) are stored with `ConfigFile` at
`user://slingshot_salvage.cfg`. Progress (current sector, hulls, score) is saved the
same way, so **Continue** resumes a run.

## Difficulty

Three levels of difficulty scale well count, fuel allowance, salvage count, gate
charge requirement and hazard density. Selected in Settings and applied to newly
started runs.

## Project layout

- `Assets/Scenes/Main.tscn` - seeded main scene (root node + script).
- `Assets/Scripts/main.gd` - entry point, calls the scene builder.
- `Assets/Scripts/scene_builder.gd` - procedural construction of the whole scene.
- `Assets/Scripts/game.gd` - state machine, level flow, scoring, save/load.
- `Assets/Scripts/physics.gd` - n-body gravity, integration, collisions, prediction.
- `Assets/Scripts/levels.gd` - seeded generator, solvability heuristic, palettes.
- `Assets/Scripts/render.gd` - all drawing, shaders, trails, screen shake.
- `Assets/Scripts/hud.gd` - HUD, menus, settings panel.
- `Assets/Scripts/audio.gd` - runtime synthesized engine, pickups, gate, drone.
- `Assets/Scripts/settings.gd` - ConfigFile persistence.
- `Assets/Scripts/util.gd` - palette/noise/easing helpers.
