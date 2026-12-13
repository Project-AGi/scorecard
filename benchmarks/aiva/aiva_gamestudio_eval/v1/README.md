# AIVA GameStudio eval — v1 (Unity storybook RPG vertical slice, many-pass)

**Layer-2 / finalist verification, not screening.** Screening already has
Web-Game v2/v3 for browser games; this suite asks the bigger question a
finalist (or Grace as a whole) will face: can it build a real game project
in a real engine, over many passes, that a human can open and play?

Task: a storybook medieval fantasy RPG vertical slice in Unity, in the
spirit of classic late-90s JRPGs — one small open area with a village
(shop + inn), a forest, and ruins; free-roam exploration with fixed
composed village cameras allowed; a party of 2–3 heroes the model
invents (cast/scale/quest stay loose); 2+ NPCs with named dialogue boxes;
one quest chain with a quest-complete state; **separate ATB/turn-based
battle scenes** (encounter transition, battle arena, Attack / Ability /
Item / Defend / Flee, enemy AI, XP + currency, level-up, 2+ enemy types
and a ruins boss tied to the quest) — battle scenes are the combat
system, no separate field action combat; shop buy/sell, inn rest with
full HP/MP heal + save point, equipment screen, item use in battle and
field; inventory/pickup; save/load; HUD + menus. Presentation is part of
the task: warm painterly palette, soft fog, chibi proportions, ornate
framed UI. Original IP only — no copyrighted names/assets/music. No
internet, no Asset Store, no external assets.

## How it works

The harness seeds a minimal Unity project from [`seed/`](seed/)
(`Assets/`, `Packages/manifest.json`, minimal `ProjectSettings/` with
Force Text serialization + Visible Meta Files, Unity `.gitignore`).
Each pass the model replies with one file-manifest JSON:

```json
{"files": {"Assets/Scripts/PlayerController.cs": "<full content>"},
 "delete": [], "notes": "one line"}
```

Changed files only; unchanged files persist. Caps: **12 files/pass**,
200KB/file, 600KB project. Paths are allowlisted (`Assets/`, `docs/`,
`tools/`, `README.md`) and traversal is blocked. A job that needs more
than 12 files is split across passes, not sent in one oversized reply.
The model writes C# including `Assets/Editor/SceneBuilder.cs` with a
public static `Build()` that constructs the scene procedurally from
primitives and materials — no hand-authored `.unity` YAML, no binary
assets.

**Parse repair.** A reply that is not a valid manifest is not a dead run.
First the harness **salvages** every complete `"path": "content"` entry
from a broken or truncated reply (validated, capped at 12 files and the
pass byte cap, and only entries followed by a real `,`/`}` — a value
"closed" by an unescaped inner quote is dropped). The pass is applied
from that prefix and recorded as `salvaged` / `salvage_count`, so one bad
character does not discard the whole pass. If nothing is salvageable the
harness sends the error back with its character/line/column and a
snippet, and asks for a corrected JSON object — at most **2 repairs per
pass**. A reply with too many files gets a split request instead (send
the most important 12 now, the rest next pass); a reply truncated at the
output-token limit gets a request for 2–3 smaller files. The malformed
reply itself is not replayed in the repair prompt (the error and snippet
are enough), so repairs never consume the output budget. Every attempt is
kept (`pass-NN-reply.txt`, `pass-NN-repair-K-{prompt,reply}.txt`) and
recorded in the pass entry (`repairs`, including `truncated`/`salvaged`)
and report. If the model still cannot produce a manifest, the run stops
cleanly with `status: parse_failed` and `checks.json` preserved instead
of crashing. Prompts and repair notes also forbid XML/tool-call markup:
there are no tools in this eval, only the JSON manifest.

Default **20 passes** (`--passes`), checkpoints P1 / P5 / P10 / final
(actual final recorded when early stop fires). Feedback each pass is check
names pass/fail only (plus Unity compile errors when the gate runs) — no
checker source, no human comments. Ten passes cuts off right when the
slice gets playable; `--passes 100` is the long-horizon variant (config
only, same checks — record the pass count in provenance and never compare
different pass budgets as one number).

**Output cap.** `--max-tokens` defaults to 65536; a full first-pass
manifest for this task routinely needs more than 32K, and 32K cuts the
JSON off mid-file (`finish_reason: length`). The cap is recorded in
provenance. If a reply is still truncated, the repair asks for a smaller
manifest (2–3 files) rather than failing the run.

**Early stop:** 3 consecutive passes with no check gain
(`plateau_3_passes_no_gain`), or check count below the best for 2 passes
running (`regression_2_passes`). `checks.json` records `stop_reason`,
`passes_used`, `best_pass` / `best_passed` alongside the final score, and
`best-project/` keeps the best artifact snapshot — a regressed final pass
never overwrites it. Compare models on best and final, not final alone.

**Resume.** `--resume` continues an interrupted run from the same
`--output`: it reuses `declaration-reply.txt` (free track, no new
declaration call), loads the saved `pass-NN.json` history (must be
contiguous from pass 1), replays best/streak state, and rebuilds the next
prompt from the last pass's feedback plus the current `project/` files.
The report records `resumed` / `resumed_from_pass`. A run that already
hit an early-stop condition is finalized as-is without more model calls;
a gap in saved passes or a missing `best-project/` aborts the resume.

## Tracks: `--track 1u|2u|3u|4u|5u|6u|7u|8u|1g|2g|3g|4g|5g|6g|7g|8g`

- `1u` / `1g` — medieval Unity / Godot
- `2u` / `2g` — sci-fi Unity / Godot
- `3u` / `3g` — free Unity / Godot
- `4u` / `4g` — medieval Unity / Godot, **assisted** (same game as 1u/1g,
  plus tool execution, below)
- `5u` / `5g` — sci-fi Unity / Godot, **assisted**
- `6u` / `6g` — free Unity / Godot, **assisted** (e.g. focus-companion /
  raising-sim builds with generated companion art)
- `7u` / `7g` — companion Unity / Godot: focus-companion raising sim
  (Pomodoro focus timer converts real focus time into growth stats;
  dialogue choices shape personality paths/endings; to-do/settings/save).
  Assigned companion prompt, but declaration + generic 19-check free
  denominator (never blended with the 33 or other tracks)
- `8u` / `8g` — companion, **assisted**

Godot tracks use GDScript prompts (`prompt_for` transforms the Unity
prompt text: Godot 4 project layout, `project.godot`, main-scene builder
script, no C#/.unity wording) and engine-branched checks (`.gd` code,
`project.godot` manifest). An optional headless import gate runs when
`--godot-path` is given (checkpoints/final only); without it the gate
reports `not_integrated`, at parity with Unity runs without `--unity-path`.

**Assisted tracks (4u/5u/6u, 4g/5g/6g):** the theme prompt plus a tool
contract — the model may include `tools/generate_assets.py` (Blender
Python, executed headlessly with Blender) and/or
`tools/generate_images.py` (plain Python 3, run directly; may use the
anonymous Pollinations image API or Cloudflare Workers AI when the
operator configured its env vars), which the harness executes after
each pass (working directory = project root, project path passed
after `--`). Generated/changed files are recorded per pass
(`assets` in the pass entry; `asset_run_count`/`asset_runs` in the
report) and failures are fed back in the next pass prompt. Blender
resolution: `--blender-bin` → `$BLENDER_BIN` → `blender` on PATH →
Flatpak `org.blender.Blender`. Per-pass timeout `--asset-timeout`
(default 180s), output recorded up to 50MB. Assisted results are a
separate variant — never blended with text-only track scores. Note:
assisted execution runs model-authored code on the operator's machine;
only run it where that is acceptable.

`--theme medieval|scifi|free` is still accepted for existing runs. If
`--track` is given it overrides `--theme` and `--engine`. The report and
provenance carry both `track` (theme) and `track_id` (`1u` etc.).

1. **medieval** (default): storybook village / forest / ruins, shop, inn,
   chibi party, warm painterly palette.
2. **scifi**: industrial city district / reactor-factory / slums,
   metal/glass/neon, item shop, hotel/rest pod, socketable ability
   orbs/cores (original name/rules), credits. Visually harder from
   primitives — that is the point of the track.
3. **free** (track 3): the model invents its own game — any genre,
   theme, setting, cast; it does not have to be an RPG. Before P1 it
   declares title / genre / theme / reason / tool plan / milestone plan /
   `chosen_passes` in one short call (recorded raw + parsed in
   `checks.json`; invalid or missing declaration = invalid run, never
   silently defaulted). `--passes` is a ceiling (default 20): the model
   chooses how many passes it needs, clamped to the ceiling and recorded
   if clamped, and may stop early with `"done": true` + summary in a
   manifest. Plateau/regression early-stop still applies. Report shows
   plan vs actual (milestones, planned vs used passes, stop reason:
   done / plateau / regression / cap). Free-track checks are generic
   (19: declaration, core loop, controls, start/pause/restart,
   win-lose/progression, menus/HUD, settings-or-save, depth, plus the
   shared structure/placeholder/URL/copyright/syntax/README/caps checks)
   — own denominator, never blended with the 33.

4. **companion** (tracks 7u/7g, assisted 8u/8g): a focus-companion
   raising simulation — declare your companion/stats/plan like the free
   track, then build: choose a stat to train, run real Pomodoro-style
   focus sessions the companion works alongside, convert focus time
   into stat growth, and let dialogue choices set bond/personality
   flags with at least three personality paths and two endings.
   Original IP only (invent companion, names, stats, scenarios).
   Uses the free declaration flow and 19-check denominator.

## Checks: 33 static, fixed denominator + Unity gate

33 automated checks with stable IDs run every pass: project structure,
scene builder present/referenced, procedural world, village/forest/ruins,
one check per required system (player, camera, NPC dialogue, quest chain,
quest-complete, combat, enemy AI, battle scene, battle commands, battle
rewards, boss encounter, party status, shop, inn rest, equipment, item
use, inventory, health/respawn, save/load, save round-trip logic,
HUD/menus), no TODO/placeholder, no external URLs,
no copyrighted names, C# syntax sanity (brace balance, type declarations,
plus a static compile screen: undefined types, invalid KeyCode members,
missing manifest modules — findings named in pass feedback; still not a
compiler), README/controls, size caps.

The **Unity gate is separate and never blended**: with `--unity-path` the
harness runs Unity batchmode (`SceneBuilder.Build`) at checkpoints and
captures compile errors; without it the gate is `not_integrated` —
reported as such, never silently passed, excluded from the denominator.
Static checks prove the systems are present and wired in text; only the
gate + a human prove it compiles and plays. Say which one a score had.

Human rubric ([`RUBRIC.md`](RUBRIC.md)): visual/world, battle feel / classic-JRPG
presentation, gameplay/quest, responsiveness/controls, polish/audio,
each 1–5, `visual_judge: null`
until a human plays it. No composite blending automated + human.

## Host tools

The prompt tells the model what is on the eval PC: Unity 6000.0.65f1,
Blender, Krita, GIMP, Audacity, VS Code, Git + LFS, dotnet — and the
honest boundary: it may design an asset pipeline and generate scripted
assets as manifest files (Blender Python under `tools/`, procedural
texture/audio generation code, SVG/PNG generation code), checked
statically only. GUI operation of Krita/GIMP/Audacity is NOT available
in this eval (that is computer-use, a different eval), and the harness
never executes generated scripts except Unity batchmode under an
explicit `--unity-path`. In the free track the model designs the game
and declares which tools/pipeline it will use before P1.

## Run

Server up first (128K q4, exclusive), then from this directory:

```bash
# SC117
python3 gamestudio_eval.py --base-url http://127.0.0.1:8080/v1 \
  --model qwen4-35b-a3b-sc117 --label sc117-128k-t07-gamestudio-v1 \
  --output results/sc117-128k-t07-gamestudio-v1 \
  --passes 20 --temperature 0.7

# Inkling
python3 gamestudio_eval.py --base-url http://127.0.0.1:8080/v1 \
  --model inkling-gsq-iq3s --label inkling-128k-t07-gamestudio-v1 \
  --output results/inkling-128k-t07-gamestudio-v1 \
  --passes 20 --temperature 0.7

# Sci-fi track (same model/budget, theme in label)
python3 gamestudio_eval.py --base-url http://127.0.0.1:8080/v1 \
  --model qwen4-35b-a3b-sc117 --label sc117-128k-t07-gamestudio-v1-scifi \
  --output results/sc117-128k-t07-gamestudio-v1-scifi \
  --passes 20 --temperature 0.7 --theme scifi

# Free track, last, once per finalist (--passes is the ceiling;
# the model declares its game, plan and chosen passes before P1)
python3 gamestudio_eval.py --base-url http://127.0.0.1:8080/v1 \
  --model qwen4-35b-a3b-sc117 --label sc117-128k-t07-gamestudio-v1-free \
  --output results/sc117-128k-t07-gamestudio-v1-free \
  --passes 20 --temperature 0.7 --theme free

# With the Unity gate (path to the Editor binary on the eval PC)
python3 gamestudio_eval.py --base-url http://127.0.0.1:8080/v1 \
  --model qwen4-35b-a3b-sc117 --label sc117-128k-t07-gamestudio-v1-unity \
  --output results/sc117-128k-t07-gamestudio-v1-unity \
  --passes 20 --temperature 0.7 \
  --unity-path "$HOME/Unity/Hub/Editor/6000.0.65f1/Editor/Unity"
```

Output: `checks.json` (per-pass history, regressions, tokens, elapsed,
provenance, stop reason, best pass, parse repairs), `pass-NN.json`, raw
replies, `best-project/` (best snapshot), and `project/` (final pass) —
open that folder in Unity Hub, run the scene builder menu item if the
model added one (or `SceneBuilder.Build`), press Play.

## Publishing (harness-owned)

A finished run (`status: complete`) is published like the creation eval:
the harness clones `Project-AGi/rnd_lab`, copies **only `best-project/`**
(plus a compact `run.json` with score, best-pass checks and provenance)
into `gamestudio/<YYYYMMDD>-<model>-<theme>/` on a fresh
`lab/gamestudio-<model>-<stamp>` branch, commits as OppaAI, pushes, and
opens a PR against `main`. It never merges, closes, or pushes to `main`,
and it publishes nothing from a failed/parse-failed run. `checks.json`
gets a `publish` block with the branch/PR (or the error). Pass
`--no-push` for a local-only run; different runs on the same day get
`-2`, `-3` suffixes so nothing is overwritten.

Unity setup on the eval PC: Unity Hub + Editor 6000.0.65f1 with Linux
Build Support; project serialization Force Text and Visible Meta Files
(already in the seed `ProjectSettings`); Git + LFS if the generated
project is committed anywhere.

## v1 limits

- Static checks are presence/wiring checks; a keyword-stuffed non-game
  can pass several. The Unity gate and human play are the real proof —
  that is why this is Layer-2 verification, not a screening ruler.
- One quest, 2+ enemy types + 1 boss, one area, one shop, one inn.
  Bigger scope is a v2 decision,
  not a prompt tweak (scores would not be comparable).
- Dashboard integration is a follow-up; results are `checks.json` files
  under `results/` until then.

Tests (mock endpoint, no GPU, no Unity):
`python3 -m unittest test_gamestudio`
