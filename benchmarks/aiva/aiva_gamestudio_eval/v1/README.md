# AIVA GameStudio eval — v1 (Unity vertical slice, many-pass)

**Layer-2 / finalist verification, not screening.** Screening already has
Web-Game v2/v3 for browser games; this suite asks the bigger question a
finalist (or Grace as a whole) will face: can it build a real game project
in a real engine, over many passes, that a human can open and play?

Task: a medieval fantasy action-RPG vertical slice in Unity — one small
open area with a village, a forest, and ruins; player movement + camera;
2+ NPCs with dialogue; one quest chain (accept → objective → complete →
reward) with a quest-complete state; combat vs an enemy type that fights
back; inventory/pickup; health/death/respawn; save/load; HUD + menus.
Original IP only. No internet, no Asset Store, no external assets.

## How it works

The harness seeds a minimal Unity project from [`seed/`](seed/)
(`Assets/`, `Packages/manifest.json`, minimal `ProjectSettings/` with
Force Text serialization + Visible Meta Files, Unity `.gitignore`).
Each pass the model replies with one file-manifest JSON:

```json
{"files": {"Assets/Scripts/PlayerController.cs": "<full content>"},
 "delete": [], "notes": "one line"}
```

Changed files only; unchanged files persist. Caps: 40 files/pass,
200KB/file, 600KB project. Paths are allowlisted (`Assets/`, `docs/`,
`tools/`, `README.md`) and traversal is blocked. The model writes C#
including `Assets/Editor/SceneBuilder.cs` with a public static `Build()`
that constructs the scene procedurally from primitives and materials —
no hand-authored `.unity` YAML, no binary assets.

Default **8 passes** (`--passes`), checkpoints P1 / P4 / final. Feedback
each pass is check names pass/fail only (plus Unity compile errors when
the gate runs) — no checker source, no human comments. Five passes is too
few for this scope; 8 is the v1 default, and `--passes 20` / `--passes 100`
is the long-horizon variant (config only, same checks — record the pass
count in provenance and never compare different pass budgets as one number).

## Checks: 24 static, fixed denominator + Unity gate

24 automated checks with stable IDs run every pass: project structure,
scene builder present/referenced, procedural world, village/forest/ruins,
one check per required system (player, camera, NPC dialogue, quest chain,
quest-complete, combat, enemy AI, inventory, health/respawn, save/load,
save round-trip logic, HUD/menus), no TODO/placeholder, no external URLs,
no copyrighted names, C# syntax sanity (brace balance, type declarations —
a truncation guard, not a compiler), README/controls, size caps.

The **Unity gate is separate and never blended**: with `--unity-path` the
harness runs Unity batchmode (`SceneBuilder.Build`) at checkpoints and
captures compile errors; without it the gate is `not_integrated` —
reported as such, never silently passed, excluded from the denominator.
Static checks prove the systems are present and wired in text; only the
gate + a human prove it compiles and plays. Say which one a score had.

Human rubric ([`RUBRIC.md`](RUBRIC.md)): visual/world, gameplay/quest,
responsiveness/controls, polish/audio, each 1–5, `visual_judge: null`
until a human plays it. No composite blending automated + human.

## Asset tools (Blender / Krita / GIMP / Audacity)

Not required in v1. Driving those GUIs is computer-use, a different eval.
Scripted asset generation is allowed as generated files under `tools/`
(e.g. Blender Python) and is checked statically only — the harness never
executes model code except Unity batchmode under an explicit
`--unity-path`. Procedural primitives + materials + lighting carry v1's
visual bar.

## Run

Server up first (128K q4, exclusive), then from this directory:

```bash
# SC117
python3 gamestudio_eval.py --base-url http://127.0.0.1:8080/v1 \
  --model qwen4-35b-a3b-sc117 --label sc117-128k-t07-gamestudio-v1 \
  --output results/sc117-128k-t07-gamestudio-v1 \
  --passes 8 --temperature 0.7

# Inkling
python3 gamestudio_eval.py --base-url http://127.0.0.1:8080/v1 \
  --model inkling-gsq-iq3s --label inkling-128k-t07-gamestudio-v1 \
  --output results/inkling-128k-t07-gamestudio-v1 \
  --passes 8 --temperature 0.7

# With the Unity gate (path to the Editor binary on the eval PC)
python3 gamestudio_eval.py --base-url http://127.0.0.1:8080/v1 \
  --model qwen4-35b-a3b-sc117 --label sc117-128k-t07-gamestudio-v1-unity \
  --output results/sc117-128k-t07-gamestudio-v1-unity \
  --passes 8 --temperature 0.7 \
  --unity-path "$HOME/Unity/Hub/Editor/6000.0.65f1/Editor/Unity"
```

Output: `checks.json` (per-pass history, regressions, tokens, elapsed,
provenance), `pass-NN.json`, raw replies, and `project/` — open that
folder in Unity Hub, run the scene builder menu item if the model added
one (or `SceneBuilder.Build`), press Play.

Unity setup on the eval PC: Unity Hub + Editor 6000.0.65f1 with Linux
Build Support; project serialization Force Text and Visible Meta Files
(already in the seed `ProjectSettings`); Git + LFS if the generated
project is committed anywhere.

## v1 limits

- Static checks are presence/wiring checks; a keyword-stuffed non-game
  can pass several. The Unity gate and human play are the real proof —
  that is why this is Layer-2 verification, not a screening ruler.
- One quest, one enemy type, one area. Bigger scope is a v2 decision,
  not a prompt tweak (scores would not be comparable).
- Dashboard integration is a follow-up; results are `checks.json` files
  under `results/` until then.

Tests (mock endpoint, no GPU, no Unity):
`python3 -m unittest test_gamestudio`
