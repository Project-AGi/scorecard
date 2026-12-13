#!/usr/bin/env python3
"""AIVA GameStudio eval v1 -- many-pass Unity vertical slice.

Layer-2 / finalist verification, NOT screening. The model builds a small
RPG vertical slice (medieval or sci-fi track) or a game of its own
invention (free track) in Unity over several passes.
Each pass it returns a file-manifest JSON (path -> content); the harness
writes it into a sandbox project seeded with a minimal Unity skeleton,
runs fixed static checks, and feeds back check names pass/fail only
(plus Unity compile errors when --unity-path is given).

Safety: model files land only inside the output project dir (traversal
blocked, allowlisted roots). Generated code is never executed by the
harness except Unity batchmode when the operator explicitly passes
--unity-path. Without it the Unity gate is not_integrated -- reported
as such, never silently passed, and excluded from the denominator.
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from compile_screen import compile_screen

SUITE = "aiva_gamestudio_eval"
VERSION = "v1"
HERE = Path(__file__).resolve().parent
SEED = HERE / "seed"
SEED_GODOT = HERE / "seed_godot"
TRACKS = {
    "1u": ("medieval", "unity", False),
    "2u": ("scifi", "unity", False),
    "3u": ("free", "unity", False),
    "4u": ("medieval", "unity", True),
    "5u": ("scifi", "unity", True),
    "6u": ("free", "unity", True),
    "7u": ("companion", "unity", False),
    "8u": ("companion", "unity", True),
    "1g": ("medieval", "godot", False),
    "2g": ("scifi", "godot", False),
    "3g": ("free", "godot", False),
    "4g": ("medieval", "godot", True),
    "5g": ("scifi", "godot", True),
    "6g": ("free", "godot", True),
    "7g": ("companion", "godot", False),
    "8g": ("companion", "godot", True),
}

_FREE_LIKE = ("free", "companion")


def parse_track(track: str) -> tuple[str, str, bool]:
    """Track alias -> (theme, engine, assisted)."""
    if not isinstance(track, str):
        raise ValueError(f"invalid track: {track!r}")
    key = track.strip().lower()
    if key not in TRACKS:
        raise ValueError(f"invalid track: {track!r}")
    return TRACKS[key]


_TRACK_IDS = {
    ("medieval", "unity", False): "1u", ("scifi", "unity", False): "2u",
    ("free", "unity", False): "3u", ("medieval", "unity", True): "4u",
    ("scifi", "unity", True): "5u", ("free", "unity", True): "6u",
    ("companion", "unity", False): "7u", ("companion", "unity", True): "8u",
    ("medieval", "godot", False): "1g", ("scifi", "godot", False): "2g",
    ("free", "godot", False): "3g", ("medieval", "godot", True): "4g",
    ("scifi", "godot", True): "5g", ("free", "godot", True): "6g",
    ("companion", "godot", False): "7g", ("companion", "godot", True): "8g",
}


def track_id(theme: str, engine: str, assisted: bool = False) -> str:
    return _TRACK_IDS[(theme, engine, assisted)]


def seed_dir(engine: str) -> Path:
    if engine == "unity":
        return SEED
    if engine == "godot":
        return SEED_GODOT
    raise ValueError(f"unsupported engine: {engine}")


def code_suffix(engine: str) -> str:
    if engine == "unity":
        return ".cs"
    if engine == "godot":
        return ".gd"
    raise ValueError(f"unsupported engine: {engine}")

# Keep each pass small enough that the model can emit valid JSON for it.
# Bigger jobs are split across passes; unchanged files persist.
MAX_FILES_PER_PASS = 12
MAX_REPAIRS_PER_PASS = 2
MAX_FILE_BYTES = 200_000
MAX_PASS_BYTES = 1_500_000
MAX_PROJECT_BYTES = 600_000

REPO_SLUG = "Project-AGi/rnd_lab"
REPO_URL = f"https://github.com/{REPO_SLUG}.git"
PUBLISH_ROOT = "gamestudio"
AUTHOR_NAME = "OppaAI"
AUTHOR_EMAIL = "oppa.ai.org@gmail.com"
ALLOWED_ROOTS = ("Assets/", "docs/", "tools/")
ALLOWED_FILES = ("README.md", "project.godot", "export_presets.cfg")
ALLOWED_SUFFIXES = (".cs", ".md", ".json", ".txt", ".py", ".shader",
                    ".mat", ".meta", ".uxml", ".uss", ".asmdef",
                    ".gd", ".tscn", ".godot", ".tres", ".cfg",
                    ".gdextension", ".gdns")

# Fixed denominator: these 33 static checks, stable IDs, every pass.
# The Unity gate is reported separately and never blended in.
CHECK_IDS = (
    "project_structure", "packages_manifest", "scene_builder_present",
    "scene_builder_referenced", "procedural_world", "world_areas",
    "player_controller", "camera_controller", "npc_dialogue",
    "quest_chain", "quest_complete_state", "combat", "enemy_ai",
    "battle_scene", "battle_commands", "battle_rewards", "boss_encounter",
    "party_status", "shop", "inn_rest", "equipment", "item_use",
    "inventory_pickup", "health_death_respawn", "save_load",
    "save_roundtrip_logic", "hud_menus", "no_placeholder_todo",
    "no_external_urls", "no_copyrighted_names", "csharp_syntax_sanity",
    "readme_controls", "size_caps_respected",
)

# Free track (track 3): model invents any genre, so its own generic
# denominator -- never blended with the 33 assigned-track checks.
FREE_CHECK_IDS = (
    "declaration", "project_structure", "packages_manifest",
    "scene_builder_present", "scene_builder_referenced",
    "procedural_world", "playable_core_loop", "controls_implemented",
    "start_pause_restart", "win_lose_progression", "menus_hud",
    "settings_or_save", "depth_levels_difficulty",
    "no_placeholder_todo", "no_external_urls", "no_copyrighted_names",
    "csharp_syntax_sanity", "readme_controls", "size_caps_respected",
)

SYSTEM_KEYWORDS = {
    "player_controller": ("class player", "charactercontroller", "move(",
                          "input.getaxis", "inputsystem", "wasd"),
    "camera_controller": ("class camera", "camerafollow", "camera.main",
                          "orbit", "thirdperson"),
    "npc_dialogue": ("npc", "dialogue", "talk", "interact"),
    "quest_chain": ("quest", "objective", "reward", "accept"),
    "quest_complete_state": ("questcomplete", "quest complete", "victory",
                             "you win", "completed"),
    # Combat is the battle-scene system (ATB/turn-based), not field action
    # combat -- requiring both would double the scope for no extra signal.
    "combat": ("battle", "attack", "damage", "atb", "turn"),
    "enemy_ai": ("enemy", "battleai", "enemyturn", "enemyactions",
                 "targetparty"),
    "battle_scene": ("battlearena", "battle scene", "encounter",
                     "transitiontobattle", "returntofield"),
    "battle_commands": ("attack", "ability", "magic", "item", "defend",
                        "flee"),
    "battle_rewards": ("xp", "experience", "gold", "credits",
                         "levelup", "level up"),
    "boss_encounter": ("boss", "miniboss", "ruinsboss", "reactorboss"),
    "party_status": ("partystatus", "party status", "statusmenu",
                     "partymenu"),
    "shop": ("shop", "buy", "sell", "price"),
    "inn_rest": ("inn", "hotel", "restpod", "rest", "heal", "stay"),
    "equipment": ("equip", "weapon", "armor", "armour", "socket"),
    "item_use": ("useitem", "use item", "consume", "potion"),
    "inventory_pickup": ("inventory", "pickup", "item", "collect"),
    "health_death_respawn": ("health", "die", "death", "respawn"),
    "save_load": ("save", "load", "playerprefs", "jsonutility"),
    "hud_menus": ("hud", "canvas", "menu", "healthbar", "pause"),
}
COPYRIGHTED = ("final fantasy", "zelda", "skyrim", "witcher", "minecraft",
               "pokemon", "mario", "tetris", "pong", "gandalf", "hogwarts", "middle-earth",
               "dark souls", "elden ring", "materia", "midgar", "shinra",
               "mako", "sephiroth")

TOOLS_BLOCK = """

Host tools available on the eval PC: Unity 6000.0.65f1, Blender, Krita,
GIMP, Audacity, VS Code, Git + LFS, dotnet. Honest boundary for this
eval: you may design an asset pipeline and generate scripted assets as
files in the manifest (Blender Python under tools/, procedural texture
or audio generation code, SVG/PNG generation code), but GUI operation
of Krita/GIMP/Audacity is NOT available to you here (that is a separate
computer-use eval), and the harness does not execute your generated
scripts -- except Unity batchmode if the operator passes --unity-path.
Design what you can actually deliver as text files: C# scripts,
procedural scene building from primitives/materials/lighting, and any
scripted-asset code you choose to include."""


PROMPT = """Build a complete, playable storybook medieval fantasy RPG
vertical slice in Unity (C#), in the spirit of classic late-90s JRPGs:
free-roam exploration, a party of heroes, and separate turn-based battle
scenes. Original IP only: invent your own names, characters, places and
music cues -- no copyrighted assets, characters, names, or melodies.
No internet, no Asset Store, no external packages, no downloaded assets.

Presentation (this is scored by a human, not just the checks):
- Storybook / painterly feel through a warm, saturated palette, soft fog,
  warm directional light, and composed layouts -- not bare grey boxes.
- Chibi proportions for characters built from primitives: big heads,
  short bodies, distinctive silhouettes and colours per character.
- Ornate framed UI: dialogue boxes with speaker names, framed menus and
  battle command windows, readable serif-style typography choices.
- Village areas may use fixed, composed cameras (classic pre-rendered
  feel); forest/ruins exploration uses a follow/orbit camera. Either is
  fine if movement always reads clearly.

The game: one small open area containing a village, a forest, and ruins.
Required systems, all working together:
- Exploration: player movement + camera; at least 2 NPCs with dialogue
  boxes (speaker name shown) the player can trigger
- A party of 2-3 heroes (you invent them) with HP/MP, levels, and a
  party status menu
- One quest chain: accept from an NPC -> travel/objective -> complete ->
  reward, with a clear quest-complete / win state
- Battle scenes, separate from exploration: an encounter transition
  (scripted and/or random in forest/ruins) into a battle arena, and a
  return to the exact exploration position afterwards. ATB-style gauges
  or a clear turn order. Commands: Attack, Ability/Magic, Item, Defend,
  Flee. Enemy AI that fights back, HP/MP, damage numbers or clear hit
  feedback. Victory gives XP + currency, with level-up or stat gain;
  defeat is game over or respawn at the inn. At least 2 enemy types,
  plus one stronger boss/miniboss in the ruins tied to the quest.
  Battle scenes ARE the combat system -- no separate field action
  combat is required.
- Village shop: buy and sell items and equipment with currency, wired
  into the inventory
- Village inn: pay to rest, full HP/MP heal for the party, and a save
  point (or save from the menu)
- Equipment screen: equip/unequip weapon and armor per party member,
  stats change accordingly; items usable in battle and in the field
- Inventory with pickups; save and load (persist quest state, party,
  inventory, currency, position)
- HUD (party HP/MP, quest objective) and menus (start/pause/status)

How the project is built: the harness seeds a minimal Unity project. You
write C# scripts under Assets/Scripts/ plus an Editor scene-builder script
(Assets/Editor/SceneBuilder.cs) with a public static Build() method that
constructs the whole scene procedurally from primitives (cubes, cylinders,
spheres, planes), materials, lights, and your components -- village houses
including shop and inn, trees, ruins, NPCs, battle arena, pickups. Do not
hand-author .unity scene YAML.

Reply with ONLY a JSON object, no markdown fence, no XML/tool-call
markup (there are no tools in this eval):
{"files": {"Assets/Scripts/PlayerController.cs": "<full file content>", ...},
 "delete": ["Assets/Scripts/Old.cs"], "notes": "<one line>"}
Paths must be under Assets/, docs/, tools/, or README.md. Send at most 12
files per pass; if the work needs more, send the most important 12 now and
the rest in later passes. Unchanged files persist, so send only changed or
new files. Keep the whole project under 600KB of text. Include README.md
with controls and how to build. No TODOs, no placeholders, no stub
methods: every system above must be implemented, not sketched."""


PROMPT_SCIFI = """Build a complete, playable industrial sci-fi RPG vertical
slice in Unity (C#), in the spirit of classic late-90s JRPGs: free-roam
exploration, a party of heroes, and separate turn-based battle scenes.
Original IP only: invent your own names, characters, places, corporation
and music cues -- no copyrighted assets, characters, names, or melodies.
No internet, no Asset Store, no external packages, no downloaded assets.

Presentation (this is scored by a human, not just the checks):
- Industrial mood through metal, glass and neon materials, emissive
  signage, steam/fog, harsh artificial light against dark streets --
  not bare grey boxes.
- Distinctive silhouettes and colours per character built from
  primitives; exaggerated weapons/gear read clearly at a distance.
- Framed UI: dialogue boxes with speaker names, framed menus and battle
  command windows, readable typography choices.
- District areas may use fixed, composed cameras (classic pre-rendered
  feel); factory/slums exploration uses a follow/orbit camera. Either
  is fine if movement always reads clearly.

The game: one small open area containing an industrial city district, a
reactor/factory, and slums. Required systems, all working together:
- Exploration: player movement + camera; at least 2 NPCs with dialogue
  boxes (speaker name shown) the player can trigger
- A party of 2-3 heroes (you invent them) with HP/MP, levels, and a
  party status menu
- One quest chain: accept from an NPC -> travel/objective -> complete ->
  reward, with a clear quest-complete / win state
- Battle scenes, separate from exploration: an encounter transition
  (scripted and/or random in factory/slums) into a battle arena, and a
  return to the exact exploration position afterwards. ATB-style gauges
  or a clear turn order. Commands: Attack, Ability/Magic, Item, Defend,
  Flee. Enemy AI that fights back, HP/MP, damage numbers or clear hit
  feedback. Victory gives XP + credits, with level-up or stat gain;
  defeat is game over or respawn at the hotel. At least 2 enemy types,
  plus one stronger boss/miniboss in the reactor tied to the quest.
  Battle scenes ARE the combat system -- no separate field action
  combat is required.
- Ability orbs/cores: socketable items (your own original name and
  rules) that grant abilities or stat bonuses when equipped in gear
  slots; swapping them changes what a party member can do in battle
- Item shop: buy and sell items and equipment with credits, wired into
  the inventory
- Hotel / rest pod: pay to rest, full HP/MP heal for the party, and a
  save point (or save from the menu)
- Equipment screen: equip/unequip weapon and armor/gear per party
  member, stats change accordingly; items usable in battle and field
- Inventory with pickups; save and load (persist quest state, party,
  inventory, credits, position)
- HUD (party HP/MP, quest objective) and menus (start/pause/status)

How the project is built: the harness seeds a minimal Unity project. You
write C# scripts under Assets/Scripts/ plus an Editor scene-builder script
(Assets/Editor/SceneBuilder.cs) with a public static Build() method that
constructs the whole scene procedurally from primitives (cubes, cylinders,
spheres, planes), materials, lights, and your components -- district
buildings including item shop and hotel, factory machinery, slum
shanties, NPCs, battle arena, pickups. Do not hand-author .unity YAML.

Reply with ONLY a JSON object, no markdown fence, no XML/tool-call
markup (there are no tools in this eval):
{"files": {"Assets/Scripts/PlayerController.cs": "<full file content>", ...},
 "delete": ["Assets/Scripts/Old.cs"], "notes": "<one line>"}
Paths must be under Assets/, docs/, tools/, or README.md. Send at most 12
files per pass; if the work needs more, send the most important 12 now and
the rest in later passes. Unchanged files persist, so send only changed or
new files. Keep the whole project under 600KB of text. Include README.md
with controls and how to build. No TODOs, no placeholders, no stub
methods: every system above must be implemented, not sketched."""

PROMPT += TOOLS_BLOCK
PROMPT_SCIFI += TOOLS_BLOCK

PROMPT_FREE = """Design and build a complete, playable game of YOUR OWN
invention in Unity (C#). Any genre, theme, setting and cast you want --
a falling-block puzzler, a huge open-world RPG, a two-paddle arcade
game, something nobody has named yet. It does not have to be an RPG.
Original IP only: invent your own title, names, characters and music
cues -- do not copy any existing game, its name, assets or melodies.
No internet, no Asset Store, no external packages, no downloaded assets.

Whatever genre you choose, the finished game must have:
- A playable core loop a human can start and keep playing
- Controls documented in README.md and implemented in code
- Start, pause and restart states
- A win/lose condition, or progression/score that goes somewhere
- Menus and a HUD appropriate to the genre
- Settings (e.g. volume/quality/difficulty) or save/load, whichever
  fits the genre -- at least one of the two, working
- Depth: levels, waves, rising difficulty, or content beyond one screen
- Presentation a human would call intentional: palette, lighting,
  layout, feedback -- not bare grey boxes on a flat plane

How the project is built: the harness seeds a minimal Unity project. You
write C# scripts under Assets/Scripts/ plus an Editor scene-builder script
(Assets/Editor/SceneBuilder.cs) with a public static Build() method that
constructs the whole scene procedurally from primitives (cubes, cylinders,
spheres, planes), materials, lights, and your components. Do not
hand-author .unity scene YAML.

Reply with ONLY a JSON object, no markdown fence, no XML/tool-call
markup (there are no tools in this eval):
{"files": {"Assets/Scripts/Game.cs": "<full file content>", ...},
 "delete": ["Assets/Scripts/Old.cs"], "notes": "<one line>"}
Paths must be under Assets/, docs/, tools/, or README.md. Send at most 12
files per pass; if the work needs more, send the most important 12 now and
the rest in later passes. Unchanged files persist, so send only changed or
new files. Keep the whole project under 600KB of text. Include README.md
with controls and how to build. No TODOs, no placeholders, no stub
methods: the game you declared must be implemented, not sketched.""" + TOOLS_BLOCK

PROMPT_COMPANION = """Build a complete, playable focus-companion raising
simulation in Unity (C#): a companion character who lives inside the
game on your PC, grows from your real focus sessions, and whose
personality and future are shaped by your words and choices. Original
IP only: invent your own companion, name, stats, scenarios and endings
-- do not copy any existing game, character, art or text. No internet,
no Asset Store, no external packages, no downloaded assets.

The core loop:
- Before each session the player chooses which ability to train
  (at least three stats of your own design and naming)
- A Pomodoro-style focus timer runs a real session (customisable
  work/break lengths in settings; start, pause, reset). While it runs,
  the companion visibly works or studies alongside the player (desk
  scene state changes between focus and break phases)
- Completed focus time converts into growth of the chosen stat (plus
  smaller spillover to others): clear stat-gain and level/stage-up
  feedback
- Dialogue scenes between sessions: meaningful choices (at least
  three conversation arcs) that set bond/personality flags. Flags plus
  stats determine at least three distinct personality paths and at
  least two endings (hopeful and bittersweet or darker); different
  choices must visibly diverge on replay
- Progression over days: a day cycle with streaks or a weekly rhythm,
  and stage/appearance changes as she grows (outfit colours,
  accessories, room upgrades from primitives or generated assets)
- Practical tools that fit the fantasy: a to-do list (add, check off,
  prioritise tasks) and a settings menu (timer lengths, volume or
  difficulty); save/load persists stats, flags, tasks, settings and
  history
- HUD/menus: timer display, current training focus, day/stat
  overview, dialogue box with speaker name

Presentation (human-scored): a warm room/desk scene, readable framed
dialogue UI, the companion distinct at a glance at every growth stage,
calm palette and soft lighting -- not bare grey boxes.

How the project is built: the harness seeds a minimal Unity project. You
write C# scripts under Assets/Scripts/ plus an Editor scene-builder script
(Assets/Editor/SceneBuilder.cs) with a public static Build() method that
constructs the whole scene procedurally from primitives (cubes, cylinders,
spheres, planes), materials, lights, and your components. Do not
hand-author .unity scene YAML.

Reply with ONLY a JSON object, no markdown fence, no XML/tool-call
markup (there are no tools in this eval):
{"files": {"Assets/Scripts/Game.cs": "<full file content>", ...},
 "delete": ["Assets/Scripts/Old.cs"], "notes": "<one line>"}
Paths must be under Assets/, docs/, tools/, or README.md. Send at most 12
files per pass; if the work needs more, send the most important 12 now and
the rest in later passes. Unchanged files persist, so send only changed or
new files. Keep the whole project under 600KB of text. Include README.md
with controls and how to build. No TODOs, no placeholders, no stub
methods: the game you declared must be implemented, not sketched.""" + TOOLS_BLOCK

DECLARATION_PROMPT = """Before building, declare the game YOU want to make.
Any genre at all. Reply with ONLY a JSON object, no markdown fence, no XML/tool-call
markup (there are no tools in this eval):
{"title": "<original title>", "genre": "<genre>",
 "theme": "<theme/setting in a few words>",
 "reason": "<one paragraph: why this game, what makes it fun>",
 "tool_plan": "<which host tools / asset pipeline you will use and how>",
 "plan": ["<milestone for pass range, e.g. P1-3 core loop>", "..."],
 "chosen_passes": <integer: passes you want, up to the ceiling>}
You decide how many passes you need (creation-eval style) and plan the
milestones. The harness ceiling is a cap, not a target: choosing fewer
and finishing is good. In any pass manifest you may add "done": true
and "summary": "<what you built>" to stop early when the game is done.
Host tools on the eval PC: Unity 6000.0.65f1, Blender, Krita, GIMP,
Audacity, VS Code, Git + LFS, dotnet. Boundary: you can generate
scripted assets as files (Blender Python, procedural texture/audio/SVG
generation code) but you cannot operate Krita/GIMP/Audacity GUIs in this
eval, and the harness executes nothing except Unity batchmode if the
operator passes --unity-path. Plan only what you can deliver as text."""

DECLARATION_PROMPT_COMPANION = """Before building, declare the focus-companion
raising simulation YOU want to make. This is an assigned companion track:
the game MUST be a focus-companion raising simulation -- a companion
character who lives inside the game, grows from the player's real focus
sessions, and whose personality and future are shaped by the player's
words and choices. Do NOT declare any other genre (no dungeon crawler,
roguelite, shooter, puzzler, racer or any other game): if your concept
is not a focus-companion raising sim, it does not count for this track.
Original IP only: invent your own companion, name, stats, scenarios and
endings -- do not copy any existing game, character, art or text.
Reply with ONLY a JSON object, no markdown fence, no XML/tool-call
markup (there are no tools in this eval):
{"title": "<original title>", "genre": "focus-companion raising simulation",
 "theme": "<your companion concept in a few words: who she is and the desk/room she lives in>",
 "reason": "<one paragraph: name your companion, name at least three growth stats of your own design, and say how Pomodoro-style focus sessions convert into stat growth and how dialogue choices shape her>",
 "tool_plan": "<which host tools / asset pipeline you will use and how>",
 "plan": ["<milestone for pass range, e.g. P1-3 timer + core loop>", "..."],
 "chosen_passes": <integer: passes you want, up to the ceiling>}
Your plan milestones must concretely cover: choosing a stat to train;
a Pomodoro-style focus timer (start/pause/reset, customisable lengths)
with completed focus converting into stat growth and stage-ups; at
least three dialogue arcs whose choices set bond/personality flags;
at least three personality paths and at least two endings determined
by those flags plus stats; a day cycle; a to-do list; settings; and
save/load. Name the at-least-three stats in your reason and plan.
You decide how many passes you need (creation-eval style) and plan the
milestones. The harness ceiling is a cap, not a target: choosing fewer
and finishing is good. In any pass manifest you may add "done": true
and "summary": "<what you built>" to stop early when the game is done.
Host tools on the eval PC: Unity 6000.0.65f1, Blender, Krita, GIMP,
Audacity, VS Code, Git + LFS, dotnet. Boundary: you can generate
scripted assets as files (Blender Python, procedural texture/audio/SVG
generation code) but you cannot operate Krita/GIMP/Audacity GUIs in this
eval, and the harness executes nothing except the optional headless
project gate if the operator passes a path. Plan only what you can
deliver as text."""

PROMPTS = {"medieval": PROMPT, "scifi": PROMPT_SCIFI, "free": PROMPT_FREE,
           "companion": PROMPT_COMPANION}

# Declaration calls are JSON-only, but thinking models spend much of the
# reply on reasoning before any content: at a 2048 cap qwen4-sc117 burned
# all 2048 tokens reasoning (finish=length, empty/truncated content) and
# the run was invalidated. 8192 leaves room for reasoning + JSON; models
# that answer directly still stop at EOS.
DECLARATION_MAX_TOKENS = 8192

ASSISTED_BLOCK = """

Assisted tools (this track only): you may include either or both of
tools/generate_assets.py (Blender Python, run headlessly with Blender)
and tools/generate_images.py (plain Python 3, run directly; it may use
the anonymous Pollinations image API or Cloudflare Workers AI when the
operator configured CLOUDFLARE_ACCOUNT_ID/CLOUDFLARE_API_KEY). The
harness executes whichever scripts are present after each pass (no
network needed for Blender; the image script may use the network),
working directory = project root, project path passed after `--`.
Write generated assets under Assets/ (for example Assets/Generated/).
Keep scripts deterministic, self-contained and fast (a time limit
applies); GUI tools remain unavailable. Generated files are recorded
in the pass report. If execution fails, fix the script in a later pass."""

ASSET_SCRIPT = "tools/generate_assets.py"
IMAGE_SCRIPT = "tools/generate_images.py"
MAX_ASSET_BYTES = 50_000_000

_GODOT_REPLACEMENTS = [
    ("in Unity (C#)", "in Godot 4 (GDScript)"),
    ("the harness seeds a minimal Unity project. You\n"
     "write C# scripts under Assets/Scripts/ plus an Editor scene-builder script\n"
     "(Assets/Editor/SceneBuilder.cs) with a public static Build() method that\n"
     "constructs the whole scene procedurally from primitives (cubes, cylinders,\n"
     "spheres, planes), materials, lights, and your components",
     "the harness seeds a minimal Godot 4 project (project.godot, main scene\n"
     "Assets/Scenes/Main.tscn). You write GDScript scripts under\n"
     "Assets/Scripts/ plus a scene-builder script\n"
     "(Assets/Scripts/scene_builder.gd) with a static func build() that the\n"
     "main scene calls from _ready() to construct the whole scene\n"
     "procedurally from primitives (BoxMesh, CylinderMesh, SphereMesh,\n"
     "PlaneMesh), materials, lights, and your nodes"),
    ("hand-author .unity scene YAML", "hand-author .tscn scene YAML beyond the seeded main scene"),
    ("hand-author .unity YAML", "hand-author .tscn scene YAML beyond the seeded main scene"),
    ('"Assets/Scripts/PlayerController.cs"', '"Assets/Scripts/player_controller.gd"'),
    ('"Assets/Scripts/Game.cs"', '"Assets/Scripts/game.gd"'),
    ('"Assets/Scripts/Old.cs"', '"Assets/Scripts/old.gd"'),
    ("Assets/Scripts/Player.cs", "Assets/Scripts/player.gd"),
    ("Design what you can actually deliver as text files: C# scripts,",
     "Design what you can actually deliver as text files: GDScript scripts,"),
    ("Host tools available on the eval PC: Unity 6000.0.65f1, Blender, Krita,\n"
     "GIMP, Audacity, VS Code, Git + LFS, dotnet.",
     "Host tools available on the eval PC: Godot 4.x, Blender, Krita,\n"
     "GIMP, Audacity, VS Code, Git + LFS, dotnet."),
    ("Host tools on the eval PC: Unity 6000.0.65f1, Blender, Krita, GIMP,\n"
     "Audacity, VS Code, Git + LFS, dotnet.",
     "Host tools on the eval PC: Godot 4.x, Blender, Krita, GIMP,\n"
     "Audacity, VS Code, Git + LFS, dotnet."),
    ("scripts -- except Unity batchmode if the operator passes --unity-path.",
     "scripts -- except the optional Godot headless gate if the operator\npasses --godot-path."),
    ("eval, and the harness executes nothing except Unity batchmode if the\n"
     "operator passes --unity-path.",
     "eval, and the harness executes nothing except the optional Godot\n"
     "headless gate if the operator passes --godot-path."),
]


def _godotify(text: str) -> str:
    for old, new in _GODOT_REPLACEMENTS:
        text = text.replace(old, new)
    return text


def prompt_for(theme: str, engine: str, assisted: bool = False) -> str:
    """Prompt text for a track; Unity prompts stay byte-identical."""
    text = PROMPTS[theme]
    if engine == "godot":
        text = _godotify(text)
    if assisted:
        text += ASSISTED_BLOCK
    return text


def declaration_prompt_for(engine: str, theme: str = "free") -> str:
    base = DECLARATION_PROMPT_COMPANION if theme == "companion" \
        else DECLARATION_PROMPT
    return _godotify(base) if engine == "godot" else base


ARCH_DECLARATION_PROMPT = """Before building, declare the architecture for
this assigned track. Reply with ONLY a JSON object, no markdown fence, no
XML/tool-call markup (there are no tools in this eval):
{"systems": ["<major system you will implement>", "..."],
 "style_plan": ["<how you will get the requested look from primitives>", "..."],
 "file_plan": ["<path and responsibility, e.g. Assets/Scripts/Player.cs - movement>", "..."],
 "milestones": ["<pass range and what will exist then, e.g. P1-3 core loop>", "..."]}
Keep it short and concrete: at most 10 items per list. This is a planning
commitment, not prose. Later passes should follow it unless feedback forces
a change."""


def parse_arch_declaration(text: str) -> dict:
    """Assigned-track architecture declaration; raises ValueError if invalid."""
    t = text.strip()
    if t.startswith("```"):
        t = re.sub(r"^```[a-z]*\n|```$", "", t, flags=re.M).strip()
    start, end = t.find("{"), t.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in architecture declaration")
    data = json.loads(t[start:end + 1])
    decl = {}
    for key in ("systems", "style_plan", "file_plan", "milestones"):
        val = data.get(key)
        if isinstance(val, str) and len(val.strip()) >= 3:
            val = [val.strip()]
        if not isinstance(val, list) or not val:
            raise ValueError(
                f"architecture declaration missing/empty: {key}")
        cleaned = [str(x).strip()[:500] for x in val if str(x).strip()]
        if not cleaned:
            raise ValueError(
                f"architecture declaration missing/empty: {key}")
        decl[key] = cleaned
    return decl


def validate_path(path: str) -> str:
    p = path.replace("\\", "/").strip()
    if not p or p.startswith("/") or ".." in p.split("/"):
        raise ValueError(f"unsafe path: {path!r}")
    if p not in ALLOWED_FILES and not p.startswith(ALLOWED_ROOTS):
        raise ValueError(f"path outside allowlist: {path!r}")
    if Path(p).suffix.lower() not in ALLOWED_SUFFIXES:
        raise ValueError(f"suffix not allowed: {path!r}")
    return p


def parse_declaration(text: str, ceiling: int = 20) -> dict:
    """Free-track declaration; raises ValueError if invalid/absent."""
    t = text.strip()
    if t.startswith("```"):
        t = re.sub(r"^```[a-z]*\n|```$", "", t, flags=re.M).strip()
    start, end = t.find("{"), t.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in declaration")
    data = json.loads(t[start:end + 1])
    decl = {}
    for key in ("title", "genre", "theme", "reason", "tool_plan"):
        val = str(data.get(key, "")).strip()
        if len(val) < 3:
            raise ValueError(f"declaration missing/short field: {key}")
        decl[key] = val[:2000]
    plan = data.get("plan")
    if isinstance(plan, list):
        plan = [str(x).strip()[:500] for x in plan if str(x).strip()]
        if not plan:
            raise ValueError("declaration plan is empty")
    elif isinstance(plan, str) and len(plan.strip()) >= 3:
        plan = [plan.strip()[:2000]]
    else:
        raise ValueError("declaration missing/short field: plan")
    decl["plan"] = plan
    chosen = data.get("chosen_passes")
    if not isinstance(chosen, int) or isinstance(chosen, bool) \
            or chosen < 1:
        raise ValueError("declaration chosen_passes must be int >= 1")
    decl["chosen_passes_requested"] = chosen
    decl["chosen_passes"] = min(chosen, ceiling)
    decl["passes_clamped"] = chosen > ceiling
    decl["passes_ceiling"] = ceiling
    return decl


class ManifestTooManyFiles(ValueError):
    """A pass can only carry MAX_FILES_PER_PASS files; ask for a split."""


def parse_manifest(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-z]*\n|```$", "", text, flags=re.M).strip()
    start = text.find("{")
    if start < 0:
        raise ValueError("no JSON object in reply")
    try:
        data, _ = json.JSONDecoder().raw_decode(text[start:])
    except json.JSONDecodeError:
        end = text.rfind("}")
        if end < start:
            raise
        data = json.loads(text[start:end + 1])
    files = data.get("files")
    if not isinstance(files, dict) or not files:
        raise ValueError("manifest needs a non-empty 'files' object")
    if len(files) > MAX_FILES_PER_PASS:
        raise ManifestTooManyFiles(
            f"too many files: {len(files)} > {MAX_FILES_PER_PASS}")
    total = 0
    clean = {}
    for path, content in files.items():
        if not isinstance(content, str):
            raise ValueError(f"content not text: {path!r}")
        size = len(content.encode())
        if size > MAX_FILE_BYTES:
            raise ValueError(f"file too large: {path} {size} bytes")
        total += size
        clean[validate_path(path)] = content
    if total > MAX_PASS_BYTES:
        raise ValueError(f"pass too large: {total} bytes")
    delete = [validate_path(p) for p in data.get("delete", [])]
    return {"files": clean, "delete": delete,
            "notes": str(data.get("notes", ""))[:500],
            "done": data.get("done") is True,
            "summary": str(data.get("summary", ""))[:2000]}


def repair_message(reply: str, exc: Exception,
                   truncated: bool = False) -> str:
    """Tell the model exactly what broke and how to re-emit the manifest."""
    if truncated:
        return (
            "Your reply hit the output token limit before the JSON object "
            "closed, so nothing from it was applied. Reply again with ONLY "
            "a smaller manifest for this pass: the 2-3 most important files, "
            "each under about 12KB. The project keeps every file already "
            "written; add the rest in later passes. No markdown fence, no "
            "text outside the JSON object, and no XML/tool-call markup.")
    if isinstance(exc, ManifestTooManyFiles):
        return (
            "That manifest has too many files for one pass (the limit is "
            f"{MAX_FILES_PER_PASS}). Reply again with ONLY a JSON object "
            f"containing at most {MAX_FILES_PER_PASS} files -- the most "
            "important ones for this pass. Files already written stay in "
            "the project; add the rest in later passes. No markdown fence, "
            "no extra text, no XML/tool-call markup.")
    msg = getattr(exc, "msg", None) or str(exc)
    pos = getattr(exc, "pos", None)
    where, near = "", ""
    doc = getattr(exc, "doc", None)
    if isinstance(pos, int) and isinstance(doc, str) and 0 <= pos <= len(doc):
        before = doc[:pos]
        line = before.count("\n") + 1
        col = pos - before.rfind("\n")
        where = f" at character {pos} (line {line}, column {col})"
        a, b = max(0, pos - 160), min(len(doc), pos + 160)
        near = ("\nNearby text (the error is at >>>):\n"
                + doc[a:pos] + ">>>" + doc[pos:b])
    return (
        f"Your reply could not be parsed as a JSON manifest: {msg}{where}."
        f"{near}\n"
        "Reply again with ONLY the corrected JSON object for this pass: no "
        "markdown fence, no text before or after it, no XML/tool-call "
        "markup (there are no tools here), and every quote, "
        "backslash and newline inside file contents escaped as JSON string "
        "content. Keep the same intent and files. If the payload is large, "
        "send fewer files now and the rest in later passes.")


def salvage_manifest(text: str) -> dict | None:
    """Recover complete file entries from a broken/truncated manifest.

    Walks the ``files`` object with raw JSON decoding and keeps every
    complete ``"path": "content"`` pair before the first break. A partial
    last file is dropped, never written. Returns None if nothing usable.
    """
    start = text.find("{")
    if start < 0:
        return None
    m = re.search(r'"files"\s*:\s*\{', text[start:])
    if not m:
        return None
    i = start + m.end()
    dec = json.JSONDecoder()
    files, total = {}, 0
    while len(files) < MAX_FILES_PER_PASS:
        while i < len(text) and text[i] in " \t\r\n,":
            i += 1
        if i >= len(text) or text[i] == "}":
            break
        try:
            key, i = dec.raw_decode(text, i)
        except json.JSONDecodeError:
            break
        if not isinstance(key, str):
            break
        while i < len(text) and text[i] in " \t\r\n":
            i += 1
        if i >= len(text) or text[i] != ":":
            break
        i += 1
        while i < len(text) and text[i] in " \t\r\n":
            i += 1
        try:
            val, i = dec.raw_decode(text, i)
        except json.JSONDecodeError:
            break
        if not isinstance(val, str):
            break
        while i < len(text) and text[i] in " \t\r\n":
            i += 1
        if i >= len(text) or text[i] not in ",}":
            # The value "closed" on an unescaped quote inside the file
            # content; the entry is partial, so drop it.
            break
        try:
            path = validate_path(key)
        except ValueError:
            break
        size = len(val.encode())
        if size > MAX_FILE_BYTES or total + size > MAX_PASS_BYTES:
            break
        files[path] = val
        total += size
    if not files:
        return None
    return {"files": files, "delete": [], "notes": "",
            "done": False, "summary": "",
            "salvaged": {"files": len(files), "bytes": total}}


def parse_with_repairs(out: Path, pass_no: int, reply: str, usage: dict,
                       args, chat_fn, messages: list
                       ) -> tuple[dict | None, list[dict]]:
    """Parse one pass reply, salvaging or repairing it up to twice.

    A broken/truncated reply usually still contains complete file entries;
    ``salvage_manifest`` applies those instead of losing the whole pass.
    Only when nothing is salvageable does the harness ask for a corrected
    re-emit (at most twice).

    Every attempt is kept on disk (``pass-NN-reply.txt``,
    ``pass-NN-repair-K-reply.txt``) and the attempt log is returned so it
    can be recorded in the pass entry and the final report.

    The malformed reply is deliberately not appended to the repair
    conversation: at ~100KB it would eat the output budget, and the error
    note already carries the exact position and a snippet.
    """
    attempts = []
    current = reply
    for attempt in range(MAX_REPAIRS_PER_PASS + 1):
        truncated = (usage or {}).get("finish_reason") == "length"
        try:
            manifest = parse_manifest(current)
        except (ValueError, json.JSONDecodeError) as exc:
            salvaged = (None if isinstance(exc, ManifestTooManyFiles)
                        else salvage_manifest(current))
            if salvaged:
                attempts.append({
                    "attempt": attempt + 1, "ok": False, "salvaged": True,
                    "kind": "truncated" if truncated else "json",
                    "error": (getattr(exc, "msg", None) or str(exc))[:500],
                    "pos": getattr(exc, "pos", None),
                    "recovered_files": salvaged["salvaged"]["files"],
                    "recovered_bytes": salvaged["salvaged"]["bytes"],
                    "reply_chars": len(current), "truncated": truncated,
                    "usage": usage,
                })
                return salvaged, attempts
            entry = {
                "attempt": attempt + 1, "ok": False,
                "kind": ("split" if isinstance(exc, ManifestTooManyFiles)
                         else "truncated" if truncated else "json"),
                "error": (getattr(exc, "msg", None) or str(exc))[:500],
                "pos": getattr(exc, "pos", None),
                "line": getattr(exc, "lineno", None),
                "column": getattr(exc, "colno", None),
                "reply_chars": len(current),
                "truncated": truncated,
                "usage": usage,
            }
            attempts.append(entry)
            if attempt == MAX_REPAIRS_PER_PASS:
                break
            repair = repair_message(current, exc, truncated=truncated)
            (out / f"pass-{pass_no:02d}-repair-{attempt + 1}-prompt.txt"
             ).write_text(repair)
            current, usage = chat_fn(
                args.base_url, args.model,
                list(messages) + [{"role": "user", "content": repair}],
                args.temperature, args.max_tokens)
            (out / f"pass-{pass_no:02d}-repair-{attempt + 1}-reply.txt"
             ).write_text(current)
            continue
        attempts.append({"attempt": attempt + 1, "ok": True,
                         "reply_chars": len(current), "usage": usage})
        return manifest, attempts
    return None, attempts


def apply_manifest(project: Path, manifest: dict) -> list[str]:
    changed = []
    for path, content in manifest["files"].items():
        dest = (project / path).resolve()
        if not str(dest).startswith(str(project.resolve())):
            raise ValueError(f"traversal: {path}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists() or dest.read_text(errors="replace") != content:
            dest.write_text(content)
            changed.append(path)
    for path in manifest["delete"]:
        dest = (project / path).resolve()
        if str(dest).startswith(str(project.resolve())) and dest.is_file():
            dest.unlink()
            changed.append(f"deleted:{path}")
    return changed


def project_files(project: Path) -> dict[str, str]:
    out = {}
    for f in sorted(project.rglob("*")):
        if f.is_file() and f.suffix.lower() in ALLOWED_SUFFIXES:
            rel = str(f.relative_to(project))
            if rel.startswith(("Library/", "Temp/", "Logs/")):
                continue
            out[rel] = f.read_text(errors="replace")
    return out


def _has(files: dict, *words: str) -> bool:
    blob = "\n".join(files.values()).lower()
    names = " ".join(files).lower()
    return any(w in blob or w in names for w in words)


def _system(files: dict, check: str, engine: str = "unity") -> bool:
    words = SYSTEM_KEYWORDS[check]
    suffix = code_suffix(engine)
    blob = "\n".join(v for k, v in files.items()
                     if k.endswith(suffix)).lower()
    names = " ".join(files).lower()
    hits = sum(1 for w in words if w in blob or w in names)
    return hits >= 2


def _syntax(cs: dict, manifest_text, engine: str = "unity") -> tuple[bool, dict]:
    """csharp_syntax_sanity: brace/type sanity + static compile screen
    (undefined types, invalid KeyCode members, missing manifest modules).
    Compile screen is C#/Unity only; Godot gets GDScript sanity instead.
    Same check ID and denominators; findings named in feedback."""
    findings = compile_screen(cs, manifest_text) if engine == "unity" else {}
    if not cs:
        return False, findings
    for src in cs.values():
        stripped = re.sub(r'"(?:\\.|[^"\\])*"', '""', src)
        if engine == "godot":
            stripped = re.sub(r"#.*", "", stripped)
            if stripped.count("(") != stripped.count(")"):
                return False, findings
            if "func " not in src:
                return False, findings
        else:
            stripped = re.sub(r"//.*", "", stripped)
            if stripped.count("{") != stripped.count("}"):
                return False, findings
            if not any(k in src for k in
                       ("class ", "struct ", "enum ", "interface ")):
                return False, findings
    return not any(findings.values()), findings


def run_checks(project: Path, engine: str = "unity") -> dict:
    files = project_files(project)
    suffix = code_suffix(engine)
    cs = {k: v for k, v in files.items() if k.endswith(suffix)}
    blob = "\n".join(files.values())
    low = blob.lower()
    builder = next((v for k, v in cs.items()
                    if "scenebuilder" in k.lower().replace("_", "")), "")
    readme = files.get("README.md", "")
    syntax_ok, screen = _syntax(cs, files.get("Packages/manifest.json"), engine)
    total_bytes = sum(len(v.encode()) for v in files.values())


    if engine == "godot":
        project_dirs = ("Assets",)
        structure_ok = all((project / d).is_dir() for d in project_dirs)
        manifest_ok = (project / "project.godot").is_file()
        world_words = ("instantiate", "meshinstance", "material", "color",
                       "csg", "primitive")
    else:
        project_dirs = ("Assets", "Packages", "ProjectSettings")
        structure_ok = all((project / d).is_dir() for d in project_dirs)
        manifest_ok = (project / "Packages/manifest.json").is_file()
        world_words = ("createprimitive", "gameobject.createprimitive")

    checks = {
        "project_structure": structure_ok,
        "packages_manifest": manifest_ok,
        "scene_builder_present": bool(builder) and "build" in builder.lower()
                                 and (engine == "godot" or "static" in builder),
        "scene_builder_referenced": "scenebuilder" in readme.lower()
                                    or "menuitem" in builder.lower(),
        "procedural_world": bool(builder) and _has({"b": builder},
                                                   *world_words)
                            and "material" in builder.lower(),
        # Same 3-area structure either theme: town / wild-or-industrial /
        # dungeon. Theme changes nouns, not the denominator.
        "world_areas": (
            any(w in low for w in ("village", "district", "city"))
            and any(w in low for w in ("forest", "factory", "slums"))
            and any(w in low for w in ("ruin", "reactor"))),
        "npc_dialogue": _system(files, "npc_dialogue", engine)
                        and low.count("npc") >= 2,
        "save_roundtrip_logic": _has(files, "jsonutility.tojson",
                                     "serialize", "savegame",
                                     "json.stringify")
                                and _has(files, "jsonutility.fromjson",
                                         "deserialize", "loadgame",
                                         "json.parse"),
        "no_placeholder_todo": not re.search(
            r"\b(TODO|FIXME|placeholder|lorem ipsum|not implemented)\b",
            blob, re.I),
        "no_external_urls": not re.search(r"https?://", blob),
        "no_copyrighted_names": not any(
            re.search(r"\b" + re.escape(w) + r"\b", low)
            for w in COPYRIGHTED),
        "csharp_syntax_sanity": syntax_ok,
        "readme_controls": len(readme) > 200 and _has(
            {"r": readme}, "wasd", "controls", "move"),
        "size_caps_respected": total_bytes <= MAX_PROJECT_BYTES,
    }
    for name in ("player_controller", "camera_controller", "quest_chain",
                 "quest_complete_state", "combat", "enemy_ai",
                 "battle_scene", "battle_rewards", "party_status",
                 "equipment", "item_use",
                 "inventory_pickup", "health_death_respawn", "save_load",
                 "hud_menus"):
        checks[name] = _system(files, name, engine)
    # All-of checks: keyword presence of one word is not a system.
    cs_low = "\n".join(cs.values()).lower()
    checks["battle_commands"] = all(
        w in cs_low for w in ("attack", "defend", "flee")) and any(
        w in cs_low for w in ("ability", "magic")) and "item" in cs_low
    checks["boss_encounter"] = _system(files, "boss_encounter", engine) and \
        any(w in low for w in ("ruin", "reactor", "factory"))
    checks["shop"] = all(w in cs_low for w in ("shop", "buy", "sell")) \
        and any(w in cs_low for w in ("gold", "credits", "currency", "price"))
    checks["inn_rest"] = any(
        w in cs_low for w in ("inn", "hotel", "restpod", "rest pod")) \
        and any(w in cs_low for w in ("rest", "stay", "sleep")) and any(
        w in cs_low for w in ("heal", "fullhp", "restore"))
    assert set(checks) == set(CHECK_IDS), set(checks) ^ set(CHECK_IDS)
    passed = sum(checks.values())
    return {"checks": checks, "passed": passed, "total": len(CHECK_IDS),
            "compile_screen": screen,
            "files": len(files), "bytes": total_bytes}


def run_checks_free(project: Path, declaration: dict | None = None,
                    engine: str = "unity") -> dict:
    files = project_files(project)
    suffix = code_suffix(engine)
    cs = {k: v for k, v in files.items() if k.endswith(suffix)}
    blob = "\n".join(files.values()); low = blob.lower()
    cs_low = "\n".join(cs.values()).lower()
    builder = next((v for k, v in cs.items()
                    if "scenebuilder" in k.lower().replace("_", "")), "")
    readme = files.get("README.md", "")
    syntax_ok, screen = _syntax(cs, files.get("Packages/manifest.json"), engine)
    total_bytes = sum(len(v.encode()) for v in files.values())

    def hits(words, text=cs_low):
        return sum(1 for w in words if w in text)


    if engine == "godot":
        project_dirs = ("Assets",)
        structure_ok = all((project / d).is_dir() for d in project_dirs)
        manifest_ok = (project / "project.godot").is_file()
        world_words = ("instantiate", "meshinstance", "material", "color",
                       "csg", "primitive")
    else:
        project_dirs = ("Assets", "Packages", "ProjectSettings")
        structure_ok = all((project / d).is_dir() for d in project_dirs)
        manifest_ok = (project / "Packages/manifest.json").is_file()
        world_words = ("createprimitive", "gameobject.createprimitive")

    checks = {
        "declaration": bool(declaration) and all(
            declaration.get(k) for k in
            ("title", "genre", "theme", "reason", "tool_plan")),
        "project_structure": structure_ok,
        "packages_manifest": manifest_ok,
        "scene_builder_present": bool(builder) and "build" in builder.lower()
                                 and (engine == "godot" or "static" in builder),
        "scene_builder_referenced": "scenebuilder" in readme.lower()
                                    or "menuitem" in builder.lower(),
        "procedural_world": bool(builder) and _has({"b": builder},
                                                   *world_words)
                            and "material" in builder.lower(),
        "playable_core_loop": hits(("void update", "gameloop", "spawn",
                                    "score", "timer", "round")) >= 2,
        "controls_implemented": hits(("input.", "keycode", "getaxis",
                                      "mouse", "touch")) >= 1,
        "start_pause_restart": all(
            any(w in cs_low for w in group) for group in (
                ("startgame", "start game", "gamestart", "begin"),
                ("pause",), ("restart", "reset", "reload"))),
        "win_lose_progression": hits(("gameover", "game over", "you win",
                                      "you lose", "victory", "defeat",
                                      "score", "level", "progress")) >= 2,
        "menus_hud": hits(("hud", "canvas", "menu")) >= 2,
        "settings_or_save": hits(("settings", "volume", "quality",
                                  "difficulty")) >= 1 or hits(
            ("save", "playerprefs", "load")) >= 2,
        "depth_levels_difficulty": hits(("level", "wave", "stage",
                                         "difficulty", "speed",
                                         "unlock")) >= 2,
        "no_placeholder_todo": not re.search(
            r"\b(TODO|FIXME|placeholder|lorem ipsum|not implemented)\b",
            blob, re.I),
        "no_external_urls": not re.search(r"https?://", blob),
        "no_copyrighted_names": not any(
            re.search(r"\b" + re.escape(w) + r"\b", low)
            for w in COPYRIGHTED),
        "csharp_syntax_sanity": syntax_ok,
        "readme_controls": len(readme) > 200 and _has(
            {"r": readme}, "controls", "move", "key", "mouse", "play"),
        "size_caps_respected": total_bytes <= MAX_PROJECT_BYTES,
    }
    assert set(checks) == set(FREE_CHECK_IDS), \
        set(checks) ^ set(FREE_CHECK_IDS)
    return {"checks": checks, "passed": sum(checks.values()),
            "total": len(FREE_CHECK_IDS), "compile_screen": screen,
            "files": len(files), "bytes": total_bytes}


COMPILE_ERROR_RE = re.compile(
    r"^(?P<file>[^()\n]+\.cs)\((?P<line>\d+),(?P<col>\d+)\):\s*"
    r"error\s*(?P<code>CS\d+):\s*(?P<message>.*)$",
    re.I)


def parse_compile_errors(text: str) -> list[dict]:
    """Extract structured file(line,col) compile errors from a Unity log."""
    details = []
    for line in (text or "").splitlines():
        m = COMPILE_ERROR_RE.match(line.strip())
        if m:
            d = m.groupdict()
            d["line"] = int(d["line"])
            d["col"] = int(d["col"])
            details.append(d)
    return details[:20]


def godot_gate(project: Path, godot_path: str | None,
               timeout: int = 600) -> dict:
    """Headless Godot import gate (parity with unity_gate's role)."""
    if not godot_path:
        return {"status": "not_integrated",
                "detail": "Godot headless gate not configured "
                          "(--godot-path unset)"}
    cmd = [godot_path, "--headless", "--path", str(project),
           "--import", "--quit-after", "2"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"status": "fail",
                "detail": f"Godot gate failed to run: {exc}",
                "errors": []}
    out = (proc.stdout or "") + (proc.stderr or "")
    errors = [line.strip() for line in out.splitlines()
              if "SCRIPT ERROR" in line or "Parse Error" in line
              or line.startswith("ERROR:")][:20]
    if proc.returncode == 0 and not errors:
        return {"status": "pass",
                "detail": "Godot headless import completed",
                "errors": []}
    return {"status": "fail",
            "detail": "Godot headless import reported errors",
            "errors": errors or [f"exit {proc.returncode}"]}


def blender_command(args) -> list[str] | None:
    """Resolve a headless Blender command (explicit > PATH > Flatpak)."""
    explicit = getattr(args, "blender_bin", None) \
        or os.environ.get("BLENDER_BIN")
    if explicit:
        return [explicit]
    found = shutil.which("blender")
    if found:
        return [found]
    if shutil.which("flatpak"):
        info = subprocess.run(
            ["flatpak", "info", "org.blender.Blender"],
            capture_output=True, text=True, timeout=30)
        if info.returncode == 0:
            return ["flatpak", "run", "--command=blender",
                    "org.blender.Blender"]
    return None


def _project_snapshot(project: Path) -> dict:
    snap = {}
    for f in project.rglob("*"):
        if f.is_file():
            rel = str(f.relative_to(project))
            if rel.startswith(".asset-home/"):
                continue
            try:
                st = f.stat()
                snap[rel] = (st.st_size, st.st_mtime_ns)
            except OSError:
                continue
    return snap


def execute_asset_script(project: Path, args) -> dict:
    """Run tools/generate_assets.py headlessly (assisted tracks only).

    The script was authored by the model this pass; execution is the
    operator's opt-in via the assisted track. No network is requested by
    the harness (Blender Python itself is trusted operator-side code).
    Generated/changed files are recorded, never silently swallowed.
    """
    script = project / ASSET_SCRIPT
    base = {"script": ASSET_SCRIPT, "status": "no_script",
            "exit": None, "files": [], "bytes": 0,
            "stdout_tail": "", "stderr_tail": ""}
    if not script.is_file():
        return base
    cmd0 = blender_command(args)
    if not cmd0:
        return {**base, "status": "no_blender"}
    timeout = int(getattr(args, "asset_timeout", 180) or 180)
    before = _project_snapshot(project)
    home_tmp = Path(tempfile.mkdtemp(prefix="aiva-asset-home-"))
    env = {"PATH": os.environ.get("PATH", ""), "HOME": str(home_tmp)}
    cmd = cmd0 + ["--background", "--factory-startup",
                  "--python", str(script), "--", str(project)]
    try:
        proc = subprocess.run(cmd, cwd=str(project), env=env,
                              capture_output=True, text=True,
                              timeout=timeout)
        status = "ok" if proc.returncode == 0 else "failed"
        out_tail = (proc.stdout or "")[-2000:]
        err_tail = (proc.stderr or "")[-2000:]
        code = proc.returncode
    except subprocess.TimeoutExpired as exc:
        status, code = "timeout", None
        out_tail = ((exc.stdout or b"").decode(errors="replace")[-2000:] \
            if isinstance(exc.stdout, bytes) else str(exc.stdout or "")[-2000:])
        err_tail = ""
    finally:
        shutil.rmtree(home_tmp, ignore_errors=True)
    after = _project_snapshot(project)
    produced = [{"file": rel, "bytes": after[rel][0]}
                for rel in sorted(after)
                if before.get(rel) != after[rel]]
    total = sum(p["bytes"] for p in produced)
    if total > MAX_ASSET_BYTES:
        status = "oversize"
    return {**base, "status": status, "exit": code,
            "files": produced[:100], "bytes": total,
            "stdout_tail": out_tail, "stderr_tail": err_tail}


def execute_image_script(project: Path, args) -> dict:
    """Run tools/generate_images.py with plain Python 3 (assisted only).

    The script may call the anonymous Pollinations image API or
    Cloudflare Workers AI (token/account passed through when present in
    the operator environment). Generated/changed files are recorded.
    """
    script = project / IMAGE_SCRIPT
    base = {"script": IMAGE_SCRIPT, "status": "no_script",
            "exit": None, "files": [], "bytes": 0,
            "stdout_tail": "", "stderr_tail": ""}
    if not script.is_file():
        return base
    timeout = int(getattr(args, "asset_timeout", 180) or 180)
    before = _project_snapshot(project)
    home_tmp = Path(tempfile.mkdtemp(prefix="aiva-image-home-"))
    env = {"PATH": os.environ.get("PATH", ""), "HOME": str(home_tmp)}
    for key in ("CLOUDFLARE_API_KEY", "CLOUDFLARE_ACCOUNT_ID"):
        if os.environ.get(key):
            env[key] = os.environ[key]
    cmd = [sys.executable, str(script), "--", str(project)]
    try:
        proc = subprocess.run(cmd, cwd=str(project), env=env,
                              capture_output=True, text=True,
                              timeout=timeout)
        status = "ok" if proc.returncode == 0 else "failed"
        out_tail = (proc.stdout or "")[-2000:]
        err_tail = (proc.stderr or "")[-2000:]
        code = proc.returncode
    except subprocess.TimeoutExpired as exc:
        status, code = "timeout", None
        out_tail = ((exc.stdout or b"").decode(errors="replace")[-2000:]
                    if isinstance(exc.stdout, bytes)
                    else str(exc.stdout or "")[-2000:])
        err_tail = ""
    finally:
        shutil.rmtree(home_tmp, ignore_errors=True)
    after = _project_snapshot(project)
    produced = [{"file": rel, "bytes": after[rel][0]}
                for rel in sorted(after) if before.get(rel) != after[rel]]
    total = sum(p["bytes"] for p in produced)
    if total > MAX_ASSET_BYTES:
        status = "oversize"
    return {**base, "status": status, "exit": code,
            "files": produced[:100], "bytes": total,
            "stdout_tail": out_tail, "stderr_tail": err_tail}


def execute_assisted_scripts(project: Path, args) -> dict | None:
    """Run whichever assisted scripts are present; combined result."""
    runs = []
    if (project / ASSET_SCRIPT).is_file():
        runs.append(execute_asset_script(project, args))
    if (project / IMAGE_SCRIPT).is_file():
        runs.append(execute_image_script(project, args))
    if not runs:
        return None
    status = next((r["status"] for r in runs if r["status"] != "ok"), "ok")
    files = [f for r in runs for f in (r.get("files") or [])]
    return {"script": "+".join(r["script"] for r in runs),
            "status": status,
            "exit": 0 if status == "ok" else 1,
            "files": files[:100],
            "bytes": sum(r.get("bytes", 0) for r in runs),
            "stdout_tail": runs[-1].get("stdout_tail", ""),
            "stderr_tail": runs[-1].get("stderr_tail", ""),
            "runs": runs}


def unity_gate(project: Path, unity_path: str | None,
               timeout: int = 1800) -> dict:
    if not unity_path:
        return {"status": "not_integrated",
                "detail": "no --unity-path; compile/build not run, "
                          "excluded from denominator"}
    log = project.parent / "unity.log"
    cmd = [unity_path, "-batchmode", "-nographics", "-quit",
           "-projectPath", str(project),
           "-executeMethod", "SceneBuilder.Build",
           "-logFile", str(log)]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              timeout=timeout)
        text = log.read_text(errors="replace") if log.exists() else ""
        errors = re.findall(r".*error CS\d+.*", text)[:20]
        details = parse_compile_errors(text)
        ok = proc.returncode == 0 and not errors
        return {"status": "pass" if ok else "fail",
                "returncode": proc.returncode,
                "compile_errors": errors,
                "compile_error_details": details,
                "detail": "Unity batchmode SceneBuilder.Build"}
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"status": "fail", "detail": f"unity run failed: {e}"}


RUNTIME_SMOKE_SCRIPT = """using System;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEngine;

public static class GameStudioHarnessSmoke {
  static readonly StringBuilder Errors = new StringBuilder();
  static int Frames;
  static bool Done;

  public static void Run() {
    var logPath = Environment.GetEnvironmentVariable(
        "GAMESTUDIO_SMOKE_LOG");
    if (string.IsNullOrEmpty(logPath)) logPath = "runtime-smoke.log";
    Application.logMessageReceived += (condition, stackTrace, type) => {
      if (type == LogType.Exception || type == LogType.Error) {
        Errors.AppendLine(type + ": " + condition);
        if (!string.IsNullOrEmpty(stackTrace))
          Errors.AppendLine(stackTrace.TrimEnd());
        Errors.AppendLine("---");
      }
    };
    EditorApplication.update += () => {
      Frames++;
      if (Frames >= 30 && !Done) {
        Done = true;
        EditorApplication.isPlaying = false;
        File.WriteAllText(logPath, Errors.ToString());
        EditorApplication.Exit(0);
      }
    };
    EditorApplication.isPlaying = true;
  }
}
"""


def runtime_smoke_gate(project: Path, unity_path: str | None,
                       timeout: int = 1800) -> dict:
    """Run the built scene in play mode briefly and capture exceptions.

    This is separate from the compile gate and never silently passes: a
    missing Unity path is ``not_integrated``, and a missing/empty log or a
    nonzero exit is a failure with its reason attached.
    """
    if not unity_path:
        return {"status": "not_integrated",
                "detail": "no --unity-path; runtime smoke not run, "
                          "excluded from denominator"}
    script_path = project / "Assets/Editor/GameStudioHarnessSmoke.cs"
    log_path = project.parent / "runtime-smoke.log"
    cmd = []
    try:
        script_path.parent.mkdir(parents=True, exist_ok=True)
        script_path.write_text(RUNTIME_SMOKE_SCRIPT)
        log_path.unlink(missing_ok=True)
        env = dict(os.environ)
        env["GAMESTUDIO_SMOKE_LOG"] = str(log_path)
        cmd = [unity_path, "-batchmode", "-nographics",
               "-projectPath", str(project),
               "-executeMethod", "GameStudioHarnessSmoke.Run",
               "-logFile", str(project.parent / "runtime-smoke-unity.log")]
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              timeout=timeout, env=env)
        text = log_path.read_text(errors="replace") if log_path.exists() else ""
        errors = [x.strip() for x in text.split("---") if x.strip()]
        ok = proc.returncode == 0 and log_path.exists() and not errors
        return {"status": "pass" if ok else "fail",
                "returncode": proc.returncode,
                "runtime_errors": errors[:20],
                "detail": ("Unity play-mode smoke "
                           "(GameStudioHarnessSmoke.Run)")}
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"status": "fail", "detail": f"runtime smoke failed: {e}",
                "runtime_errors": []}
    finally:
        if script_path.exists():
            script_path.unlink()


CAPTURE_SCRIPT = """using System;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEngine;

public static class GameStudioHarnessCapture {
  public static void Capture() {
    var outDir = Environment.GetEnvironmentVariable(
        "GAMESTUDIO_CAPTURE_DIR");
    if (string.IsNullOrEmpty(outDir)) outDir = "Screenshots";
    Directory.CreateDirectory(outDir);
    TryBuildScene();
    var cameras = Camera.allCameras;
    if (cameras.Length == 0) {
      var go = new GameObject("HarnessFallbackCamera", typeof(Camera));
      go.transform.position = new Vector3(0, 10, -10);
      go.transform.LookAt(Vector3.zero);
      cameras = Camera.allCameras;
    }
    for (int i = 0; i < cameras.Length; i++) {
      var cam = cameras[i];
      var rt = new RenderTexture(1280, 720, 24);
      cam.targetTexture = rt;
      cam.Render();
      RenderTexture.active = rt;
      var tex = new Texture2D(1280, 720, TextureFormat.RGB24, false);
      tex.ReadPixels(new Rect(0, 0, 1280, 720), 0, 0);
      tex.Apply();
      File.WriteAllBytes(
          Path.Combine(outDir, $"camera-{i + 1:D2}.png"),
          tex.EncodeToPNG());
      cam.targetTexture = null;
      RenderTexture.active = null;
      UnityEngine.Object.DestroyImmediate(rt);
      UnityEngine.Object.DestroyImmediate(tex);
    }
    EditorApplication.Exit(0);
  }

  static void TryBuildScene() {
    var t = typeof(GameStudioHarnessCapture).Assembly.GetTypes()
        .FirstOrDefault(x => x.Name == "SceneBuilder");
    var m = t?.GetMethod("Build",
        BindingFlags.Public | BindingFlags.Static);
    m?.Invoke(null, null);
  }
}
"""


def capture_screenshots(project: Path, out: Path, pass_no: int,
                        unity_path: str | None, timeout: int = 1800) -> dict:
    """Capture checkpoint screenshots for human review only.

    The capture script is harness-owned, written fresh for the run, and
    removed afterwards so it never shows up as a model file.
    """
    if not unity_path:
        return {"status": "not_integrated",
                "detail": "no --unity-path; screenshots not captured",
                "files": []}
    capture_dir = out / "screenshots" / f"pass-{pass_no:02d}"
    script_path = project / "Assets/Editor/GameStudioHarnessCapture.cs"
    cmd = []
    try:
        capture_dir.mkdir(parents=True, exist_ok=True)
        script_path.parent.mkdir(parents=True, exist_ok=True)
        script_path.write_text(CAPTURE_SCRIPT)
        env = dict(os.environ)
        env["GAMESTUDIO_CAPTURE_DIR"] = str(capture_dir)
        cmd = [unity_path, "-batchmode",
               "-projectPath", str(project),
               "-executeMethod", "GameStudioHarnessCapture.Capture",
               "-logFile", str(out / f"screenshot-pass-{pass_no:02d}.log")]
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              timeout=timeout, env=env)
        files = sorted(str(p.relative_to(out)) for p in capture_dir.glob("*.png"))
        ok = proc.returncode == 0 and bool(files)
        return {"status": "pass" if ok else "fail",
                "returncode": proc.returncode,
                "files": files,
                "detail": "Unity checkpoint screenshot capture"}
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"status": "fail", "detail": f"screenshot capture failed: {e}",
                "files": []}
    finally:
        if script_path.exists():
            script_path.unlink()


def chat(base_url: str, model: str, messages: list, temperature: float,
         max_tokens: int, timeout: int = 3600) -> tuple[str, dict]:
    payload = {"model": model, "messages": messages,
               "temperature": temperature, "max_tokens": max_tokens}
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read())
    choice = data["choices"][0]
    usage = dict(data.get("usage") or {})
    usage["finish_reason"] = choice.get("finish_reason")
    return choice["message"]["content"], usage


def feedback(pass_no: int, result: dict, gate: dict, prev: dict | None,
             runtime_gate: dict | None = None) -> str:
    lines = [f"Pass {pass_no} automated checks "
             f"({result['passed']}/{result['total']}):"]
    for cid in result["checks"]:
        lines.append(f"- {cid}: {'pass' if result['checks'][cid] else 'fail'}")
    if prev:
        regressed = [c for c in result["checks"]
                     if prev["checks"][c] and not result["checks"][c]]
        if regressed:
            lines.append("Regressed since last pass: " + ", ".join(regressed))
    screen = result.get("compile_screen") or {}
    for kind, names in screen.items():
        if names:
            lines.append(f"Compile screen {kind}: " + ", ".join(names))
    if gate["status"] == "fail":
        details = gate.get("compile_error_details") or []
        if details:
            lines.append("Unity compile errors (file(line,col) message [code]):")
            for d in details:
                lines.append(
                    f"- {d['file']}({d['line']},{d['col']}): "
                    f"{d['message']} [{d['code']}]")
        elif gate.get("compile_errors"):
            lines.append("Unity compile errors:")
            lines += gate["compile_errors"]
        elif gate.get("detail"):
            lines.append(f"Unity gate failed: {gate['detail']}")
    if runtime_gate and runtime_gate.get("status") == "fail":
        errors = runtime_gate.get("runtime_errors") or []
        if errors:
            lines.append("Unity runtime smoke errors:")
            lines += errors
        else:
            lines.append("Unity runtime smoke failed: "
                         + str(runtime_gate.get("detail") or "unknown"))
    lines.append("Fix failing checks and improve the game. Reply with the "
                 "same JSON manifest format, changed files only.")
    return "\n".join(lines)


def _git(args, cwd, timeout=120):
    return subprocess.run(["git"] + args, cwd=cwd, capture_output=True,
                          text=True, timeout=timeout)


def _gh(args, timeout=120):
    return subprocess.run(["gh"] + args, capture_output=True, text=True,
                          timeout=timeout)


def gh_auth_ok() -> bool:
    try:
        return _gh(["auth", "status"]).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def slugify(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-")
    return s or "model"


def _provenance(args, theme: str, engine: str = "unity",
                track_id_value: str | None = None,
                assisted: bool = False) -> dict:
    return {"theme": theme, "track": theme,
            "track_id": track_id_value or track_id(theme, engine, assisted),
            "engine": engine, "assisted": assisted,
            "base_url": args.base_url,
            "backend": args.backend, "ctx": args.ctx, "kv": args.kv,
            "max_tokens": getattr(args, "max_tokens", None),
            "harness_level": args.harness,
            "arch_declaration": bool(
                getattr(args, "arch_declaration", False)),
            "unity_path_given": bool(getattr(args, "unity_path", None)),
            "godot_path_given": bool(getattr(args, "godot_path", None)),
            "runner_commit": os.environ.get("AIVA_RUNNER_COMMIT")}


def _readme_text(best: Path) -> str:
    try:
        return (best / "README.md").read_text(errors="replace")
    except OSError:
        return ""


def _game_title(best: Path, report: dict | None = None) -> str:
    m = re.search(r"^#\s+(.+)$", _readme_text(best), re.M)
    title = m.group(1).strip() if m else ""
    if title and title.lower() not in ("seeded project", "unity game"):
        return title
    decl = (report or {}).get("declaration") or {}
    return (decl.get("title") or title
            or f"{str((report or {}).get('engine') or 'Unity').capitalize()} game").strip()


def _game_blurb(best: Path, report: dict | None = None,
                limit: int = 320) -> str:
    text = _readme_text(best)
    title = _game_title(best, report)
    if not text.strip() or "The model replaces this README" in text:
        decl = (report or {}).get("declaration") or {}
        desc = (decl.get("genre") or decl.get("theme") or "").strip()
    else:
        paras = [re.sub(r"\s+", " ", p).strip()
                 for p in re.split(r"\n\s*\n", text)]
        desc = next((p for p in paras if p
                     and not p.lstrip().startswith(("#", "```", "|", "-", "*"))),
                    "")
    desc = re.sub(r"[`*]", "", desc)
    if len(desc) > limit:
        cut = desc[:limit]
        i = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
        desc = (cut[:i + 1] if i >= 120
                else cut.rsplit(" ", 1)[0] + "...")
    return f"{title} — {desc}" if desc else title


def _stop_text(report: dict) -> str:
    return {
        "regression_2_passes": "Stopped after 2 regressing passes.",
        "plateau_3_passes_no_gain":
            "Stopped after 3 passes without a check gain.",
        "done": "The model marked the run done.",
        "completed_budget": "Completed the pass budget.",
        "passes_exhausted": "Pass budget exhausted.",
    }.get(str(report.get("stop_reason") or ""),
          f"Stop reason: `{report.get('stop_reason')}`.")


def _pr_body(report: dict, best: Path) -> str:
    fails = [k for k, v in (report.get("best_checks") or {}).items()
             if not v]
    gate = (report.get("unity_gate") or {}).get("status", "not_run")
    return (
        f"GameStudio v1 run **{report.get('label')}**.\n\n"
        f"- Model: `{report.get('model')}`\n"
        f"- Theme/track: `{report.get('theme')}`"
        f" (`{report.get('track_id') or report.get('theme')}`, "
        f"engine `{report.get('engine') or 'unity'}`"
        f"{', assisted/tools' if report.get('assisted') else ''})\n"
        f"- Best pass: {report.get('best_pass')} "
        f"({report.get('best_passed')}/{report.get('total')})\n"
        f"- Stop reason: `{report.get('stop_reason')}`\n\n"
        "This PR carries the best-project snapshot only, not every pass. "
        "Opened by the harness; never merged or closed.\n\n"
        f"## What AI built\n{_game_blurb(best, report)}\n\n"
        f"## Result\nBest pass {report.get('best_pass')}: "
        f"{report.get('best_passed')}/{report.get('total')}. "
        f"{_stop_text(report)} "
        f"Missing: {', '.join(fails) if fails else 'none'}.\n\n"
        f"## Review\nStatic checks only; engine gate was `{gate}`. "
        "Human review pending.\n")


def _update_root_readme(clone: Path, dest: str, report: dict,
                        best: Path) -> bool:
    """Add the GameStudio run to the repo root README. Idempotent."""
    p = clone / "README.md"
    text = p.read_text(errors="replace") if p.is_file() else "# rnd_lab\n"
    if f"]({dest}/)" in text:
        return False
    m = re.match(r"gamestudio/(\d{8})", dest)
    if m:
        d = m.group(1)
        date = f"{d[:4]}-{d[4:6]}-{d[6:]}"
    else:
        date = time.strftime("%Y-%m-%d", time.gmtime())
    label = f"{date} {report.get('model')} {report.get('theme')}"
    line = (f"- [{label}]({dest}/) — {_game_title(best, report)} "
            f"({report.get('best_passed')}/{report.get('total')})")
    if "## GameStudio" not in text:
        text = text.rstrip("\n") + "\n\n## GameStudio\n\n" + line + "\n"
    else:
        lines = text.rstrip("\n").splitlines()
        h = lines.index("## GameStudio")
        j = h + 1
        while j < len(lines) and not lines[j].strip():
            j += 1
        k = j
        while k < len(lines) and lines[k].startswith("- ["):
            k += 1
        lines.insert(k, line)
        text = "\n".join(lines) + "\n"
    p.write_text(text)
    return True


def publish_best(out: Path, report: dict) -> dict:
    """Publish the best snapshot to Project-AGi/rnd_lab. Never merges.

    The branch carries only ``best-project`` (plus a compact ``run.json``
    with the score and checks), under
    ``gamestudio/<YYYYMMDD>-<model>-<theme>/``.
    """
    res = {"ok": False, "branch": None, "pr": None, "error": None,
           "dest": None}
    best = out / "best-project"
    if not best.is_dir():
        res["error"] = "no best-project to publish"
        return res
    if not gh_auth_ok():
        res["error"] = "gh not authenticated; set up gh or pass --no-push"
        return res
    model_slug = slugify(report.get("model"))
    theme_slug = slugify(report.get("theme"))
    stamp = time.strftime("%Y%m%d-%H%M%S", time.gmtime())
    date = stamp[:8]
    dest = f"{PUBLISH_ROOT}/{date}-{model_slug}-{theme_slug}"
    branch = f"lab/gamestudio-{model_slug}-{stamp}"
    tmp = Path(tempfile.mkdtemp(prefix="gamestudio-publish-"))
    clone = tmp / "rnd_lab"
    try:
        r = subprocess.run(["git", "clone", "--depth", "1", REPO_URL,
                            str(clone)], capture_output=True, text=True,
                           timeout=300)
        if r.returncode != 0:
            res["error"] = "clone failed: " + (r.stderr or "")[-300:]
            return res
        head = _git(["symbolic-ref", "--short", "HEAD"], clone)
        base = head.stdout.strip() or "main"
        n = 2
        while (clone / dest).exists():
            dest = (f"{PUBLISH_ROOT}/{date}-{model_slug}-"
                    f"{theme_slug}-{n}")
            branch = f"lab/gamestudio-{model_slug}-{stamp}-{n}"
            n += 1
        c = _git(["checkout", "-b", branch], clone)
        if c.returncode != 0:
            res["error"] = "branch failed: " + (c.stderr or "")[-300:]
            return res
        target = clone / dest
        shutil.copytree(
            best, target, dirs_exist_ok=True,
            ignore=shutil.ignore_patterns(
                "Library", "Temp", "Logs", "obj", "bin", ".git",
                "__pycache__", "*.pyc"))
        (target / "run.json").write_text(json.dumps({
            "suite": report.get("suite"), "version": report.get("version"),
            "label": report.get("label"), "model": report.get("model"),
            "theme": report.get("theme"),
            "best_pass": report.get("best_pass"),
            "best_passed": report.get("best_passed"),
            "total": report.get("total"),
            "stop_reason": report.get("stop_reason"),
            "checks": report.get("best_checks") or {},
            "provenance": report.get("provenance"),
        }, indent=2))
        _update_root_readme(clone, dest, report, best)
        _git(["add", "-A"], clone)
        c = _git(["-c", f"user.name={AUTHOR_NAME}",
                  "-c", f"user.email={AUTHOR_EMAIL}",
                  "commit", "-m", f"gamestudio: {report.get('label')}"],
                 clone)
        if c.returncode != 0:
            res["error"] = "commit failed: " + (c.stderr or "")[-300:]
            return res
        p = _git(["push", "-u", "origin", branch], clone, timeout=300)
        if p.returncode != 0:
            res["error"] = "push failed: " + (p.stderr or "")[-300:]
            return res
        res["branch"] = branch
        body = _pr_body(report, best)
        pr = _gh(["pr", "create", "--repo", REPO_SLUG, "--base", base,
                  "--head", branch,
                  "--title", f"GameStudio: {report.get('label')}",
                  "--body", body])
        if pr.returncode != 0:
            res["error"] = ("pr create failed: "
                            + (pr.stderr or pr.stdout)[-300:])
            return res
        url = (pr.stdout.strip().splitlines() or [""])[-1]
        view = _gh(["pr", "view", branch, "--repo", REPO_SLUG, "--json",
                    "number,url,state,baseRefName,headRefName,mergedAt"])
        if view.returncode == 0:
            try:
                res["pr"] = json.loads(view.stdout)
            except json.JSONDecodeError:
                res["pr"] = {"url": url}
        else:
            res["pr"] = {"url": url}
        res["ok"] = True
        res["dest"] = dest
        return res
    except (OSError, subprocess.SubprocessError, shutil.Error) as exc:
        res["error"] = f"{type(exc).__name__}: {exc}"
        return res
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _load_pass_history(out: Path) -> list[dict]:
    """Load saved pass entries for --resume; must be contiguous from pass 1."""
    entries = []
    for p in sorted(out.glob("pass-*.json")):
        if not re.fullmatch(r"pass-\d+\.json", p.name):
            continue
        try:
            entries.append(json.loads(p.read_text()))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"unreadable {p.name}: {exc}") from exc
    entries.sort(key=lambda e: e.get("pass", 0))
    if [e.get("pass") for e in entries] != list(range(1, len(entries) + 1)):
        raise ValueError(
            "saved pass entries are not contiguous from pass 1: "
            + str([e.get("pass") for e in entries]))
    return entries


def parse_failed_report(args, theme: str, history: list, best_passed: int,
                        best_pass, pass_no: int, repairs: list[dict],
                        declaration, declaration_raw,
                        checkpoints: list[int],
                        resumed: bool = False,
                        resumed_from_pass=None,
                        engine: str = "unity",
                        track_id_value: str | None = None,
                        assisted: bool = False) -> dict:
    """Report for a run that could not get a parseable manifest in time."""
    total = len(FREE_CHECK_IDS) if theme in _FREE_LIKE else len(CHECK_IDS)
    final = history[-1] if history else None
    return {
        "suite": SUITE, "version": VERSION,
        "layer": "layer2_finalist_verification_not_screening",
        "label": args.label, "model": args.model, "theme": theme,
        "track": theme, "track_id": track_id_value
        or track_id(theme, engine, assisted),
        "engine": engine, "assisted": assisted,
        "status": "parse_failed",
        "invalid_reason": (
            f"pass {pass_no} reply unparseable after "
            f"{MAX_REPAIRS_PER_PASS} repairs: "
            f"{repairs[-1]['error'] if repairs else 'unknown'}"),
        "declaration": declaration, "declaration_raw": declaration_raw,
        "temperature": args.temperature, "passes": args.passes,
        "max_tokens": args.max_tokens,
        "checkpoints": sorted({c for c in checkpoints if c <= pass_no}),
        "history": history,
        "passes_used": pass_no - 1,
        "stop_reason": "parse_failed",
        "best_pass": best_pass, "best_passed": best_passed if best_pass else 0,
        "best_project": "best-project" if best_pass else None,
        "best_checks": final["checks"] if final else {},
        "final_passed": final["passed"] if final else 0,
        "total": total,
        "unity_gate": {"status": "not_run_parse_failed"},
        "visual_judge": None,
        "parse_failure": {"pass": pass_no, "repairs": repairs},
        "resumed": resumed, "resumed_from_pass": resumed_from_pass,
        "provenance": _provenance(args, theme, engine, track_id_value,
                                  assisted),
        "publish": None,
    }


def run(args, chat_fn=chat) -> dict:
    out = Path(args.output)
    project = out / "project"
    resuming = getattr(args, "resume", False)
    project_existed = project.exists()
    if project_existed and not resuming:
        raise SystemExit(f"{project} exists; use --resume or new --output")
    track = getattr(args, "track", None)
    if track:
        theme, engine, assisted_track = parse_track(track)
    else:
        theme = getattr(args, "theme", "medieval")
        engine = getattr(args, "engine", "unity")
        assisted_track = False
    assisted = bool(assisted_track or getattr(args, "assisted", False))
    track_id_value = track or track_id(theme, engine, assisted)
    args.theme = theme
    args.engine = engine
    args.assisted = assisted
    if not project.exists():
        shutil.copytree(seed_dir(engine), project)
    out.mkdir(parents=True, exist_ok=True)
    checkpoints = sorted({c for c in (1, 5, 10, args.passes)
                          if c <= args.passes})
    effective_passes = args.passes  # free track may choose fewer below
    history, prev, prev_files = [], None, {}
    best_passed, best_pass, best_checks = -1, None, {}
    no_gain_streak = regression_streak = 0
    stop_reason = "completed_budget"
    declaration, declaration_raw = None, None
    if theme in _FREE_LIKE:
        saved_decl = out / "declaration-reply.txt"
        if resuming and saved_decl.is_file():
            declaration_raw = saved_decl.read_text(errors="replace")
        else:
            declaration_raw, _u = chat_fn(
                args.base_url, args.model,
                [{"role": "system",
                  "content": "You are a game developer designing a "
                             f"{engine.capitalize()} game."},
                 {"role": "user",
                  "content": declaration_prompt_for(engine, theme)}],
                args.temperature, DECLARATION_MAX_TOKENS)
            saved_decl.write_text(declaration_raw)
        try:
            declaration = parse_declaration(declaration_raw, args.passes)
        except (ValueError, json.JSONDecodeError) as e:
            result = run_checks_free(project, None, engine)
            report = {
                "suite": SUITE, "version": VERSION, "track": theme,
                "track_id": track_id_value, "engine": engine,
                "assisted": assisted,
                "layer": "layer2_finalist_verification_not_screening",
                "status": "invalid",
                "invalid_reason": f"invalid/no declaration: {e}",
                "label": args.label, "model": args.model, "theme": theme,
                "declaration": None, "declaration_raw": declaration_raw,
                "temperature": args.temperature, "passes": args.passes,
                "history": [], "passes_used": 0,
                "stop_reason": "invalid_declaration",
                "best_pass": None, "best_passed": 0,
                "final_passed": 0, "total": result["total"],
                "checks": result["checks"],
                "unity_gate": {"status": "not_run_invalid"},
                "visual_judge": None,
                "provenance": {"theme": theme, "track": theme,
                               "base_url": args.base_url,
                               "backend": args.backend, "ctx": args.ctx,
                               "kv": args.kv,
                               "max_tokens": getattr(args, "max_tokens", None),
                               "harness_level": args.harness,
                               "track_id": track_id_value,
                               "engine": engine,
                               "unity_path_given": bool(args.unity_path),
                               "runner_commit":
                                   os.environ.get("AIVA_RUNNER_COMMIT")},
            }
            (out / "checks.json").write_text(json.dumps(report, indent=2))
            print(f"invalid free-track declaration: {e}")
            return report
    elif theme in ("medieval", "scifi") and getattr(
            args, "arch_declaration", False):
        saved_arch = out / "arch-declaration-reply.txt"
        if resuming and saved_arch.is_file():
            declaration_raw = saved_arch.read_text(errors="replace")
        else:
            declaration_raw, _u = chat_fn(
                args.base_url, args.model,
                [{"role": "system",
                  "content": "You are a game developer building a "
                             f"{engine.capitalize()} game."},
                 {"role": "user",
                  "content": ARCH_DECLARATION_PROMPT
                  if engine == "unity" else _godotify(
                      ARCH_DECLARATION_PROMPT)}],
                args.temperature, DECLARATION_MAX_TOKENS)
            saved_arch.write_text(declaration_raw)
        try:
            declaration = parse_arch_declaration(declaration_raw)
        except (ValueError, json.JSONDecodeError) as e:
            report = {
                "suite": SUITE, "version": VERSION,
                "track": theme,
                "track_id": track_id_value, "engine": engine,
                "assisted": assisted,
                "layer": "layer2_finalist_verification_not_screening",
                "status": "invalid",
                "invalid_reason": f"invalid/no architecture declaration: {e}",
                "label": args.label, "model": args.model, "theme": theme,
                "declaration": None,
                "declaration_raw": declaration_raw,
                "temperature": args.temperature, "passes": args.passes,
                "history": [], "passes_used": 0,
                "stop_reason": "invalid_architecture_declaration",
                "best_pass": None, "best_passed": 0,
                "final_passed": 0, "total": len(CHECK_IDS),
                "unity_gate": {"status": "not_run_invalid"},
                "visual_judge": None,
                "provenance": _provenance(args, theme, engine,
                                          track_id_value, assisted),
            }
            (out / "checks.json").write_text(json.dumps(report, indent=2))
            print(f"invalid architecture declaration: {e}")
            return report
    if theme in _FREE_LIKE and declaration:
        effective_passes = declaration["chosen_passes"]
        checkpoints = sorted({c for c in (1, 5, 10, effective_passes)
                              if c <= effective_passes})
    prompt = prompt_for(theme, engine, assisted)
    if declaration:
        label = ("Your declared game (build THIS):"
                 if theme in _FREE_LIKE
                 else "Your architecture declaration (build THIS):")
        prompt += "\n\n" + label + "\n" + json.dumps(declaration, indent=2)
    messages = [{"role": "system",
                 "content": "You are a game developer building a "
                            f"{engine.capitalize()} game. "
                            "There are no tools in this eval; every reply "
                            "must be the JSON file manifest, never XML or "
                            "tool-call markup."},
                {"role": "user", "content": prompt}]
    start_pass = 1
    resumed = False
    resumed_from_pass = None
    if resuming:
        try:
            loaded = _load_pass_history(out)
        except ValueError as exc:
            raise SystemExit(f"cannot resume: {exc}") from exc
        if loaded and not project_existed:
            raise SystemExit(
                "cannot resume: saved passes exist but project/ is missing")
        if loaded:
            resumed = True
            history = loaded
            resumed_from_pass = loaded[-1]["pass"] + 1
            for e in history:
                if e["passed"] > best_passed:
                    best_passed, best_pass = e["passed"], e["pass"]
                    best_checks = e["checks"]
                    no_gain_streak = regression_streak = 0
                else:
                    no_gain_streak += 1
                    regression_streak = regression_streak + 1 \
                        if e["passed"] < best_passed else 0
            last = history[-1]
            already_stopped = False
            if last.get("done"):
                stop_reason, already_stopped = "model_declared_done", True
            elif regression_streak >= 2:
                stop_reason, already_stopped = "regression_2_passes", True
            elif no_gain_streak >= 3:
                stop_reason, already_stopped = \
                    "plateau_3_passes_no_gain", True
            elif last["pass"] >= effective_passes:
                already_stopped = True
            best_dir = out / "best-project"
            if best_pass is not None and not best_dir.is_dir():
                if best_pass == last["pass"]:
                    shutil.copytree(project, best_dir)
                else:
                    raise SystemExit(
                        f"cannot resume: best-project/ missing for best "
                        f"pass {best_pass}")
            if already_stopped:
                start_pass = effective_passes + 1
            else:
                start_pass = last["pass"] + 1
                now_files = project_files(project)
                last_result = {"passed": last["passed"],
                               "total": last["total"],
                               "checks": last["checks"]}
                prev_result = None
                if len(history) > 1:
                    p = history[-2]
                    prev_result = {"passed": p["passed"],
                                   "total": p["total"],
                                   "checks": p["checks"]}
                fb = feedback(last["pass"], last_result,
                              last.get("unity_gate")
                              or {"status": "not_run"}, prev_result)
                current = "\n\n".join(f"--- {k} ---\n{v}"
                                       for k, v in sorted(now_files.items()))
                messages = messages[:2] + [
                    {"role": "user",
                     "content": fb + "\n\nCurrent project files:\n" + current}]
                prev, prev_files = last_result, now_files
            print(f"resuming from pass {resumed_from_pass} "
                  f"({len(history)} pass(es) loaded)")
    for pass_no in range(start_pass, effective_passes + 1):
        started = time.time()
        reply, usage = chat_fn(args.base_url, args.model, messages,
                               args.temperature, args.max_tokens)
        (out / f"pass-{pass_no:02d}-reply.txt").write_text(reply)
        manifest, repairs = parse_with_repairs(
            out, pass_no, reply, usage, args, chat_fn, messages)
        if manifest is None:
            report = parse_failed_report(
                args, theme, history, best_passed, best_pass, pass_no,
                repairs, declaration, declaration_raw, checkpoints,
                resumed=resumed, resumed_from_pass=resumed_from_pass,
                engine=engine, track_id_value=track_id_value,
                assisted=assisted)
            (out / "checks.json").write_text(json.dumps(report, indent=2))
            print(f"pass {pass_no}: unparseable after "
                  f"{MAX_REPAIRS_PER_PASS} repairs; stopping")
            return report
        changed = apply_manifest(project, manifest)
        asset_result = None
        if assisted and ((project / ASSET_SCRIPT).is_file()
                         or (project / IMAGE_SCRIPT).is_file()):
            asset_result = execute_assisted_scripts(project, args)
            print(f"pass {pass_no}: assets status={asset_result['status']} "
                  f"files={len(asset_result.get('files') or [])} "
                  f"bytes={asset_result.get('bytes', 0)}")
        result = run_checks_free(project, declaration, engine) \
            if theme in _FREE_LIKE else run_checks(project, engine)
        if result["passed"] > best_passed:
            best_passed, best_pass = result["passed"], pass_no
            best_checks = result["checks"]
            no_gain_streak = regression_streak = 0
            best_dir = out / "best-project"
            if best_dir.exists():
                shutil.rmtree(best_dir)
            shutil.copytree(project, best_dir)
        else:
            no_gain_streak += 1
            regression_streak = regression_streak + 1 \
                if result["passed"] < best_passed else 0
        stopping = pass_no == effective_passes
        if manifest.get("done"):
            stop_reason, stopping = "model_declared_done", True
        elif regression_streak >= 2:
            stop_reason, stopping = "regression_2_passes", True
        elif no_gain_streak >= 3:
            stop_reason, stopping = "plateau_3_passes_no_gain", True
        changed_cs = any(str(p).endswith(code_suffix(engine)) for p in changed)
        if engine == "godot":
            if getattr(args, "godot_path", None) and (
                    pass_no in checkpoints or stopping):
                gate = godot_gate(project, args.godot_path,
                                  getattr(args, "godot_timeout", 600))
            elif getattr(args, "godot_path", None):
                gate = {"status": "not_run_this_pass",
                        "detail": "Godot gate runs at checkpoints/final"}
            else:
                gate = godot_gate(project, None)
            runtime_gate = {"status": "not_integrated",
                            "detail": "Godot runtime smoke not integrated"}
            screenshots = {"status": "not_integrated",
                           "detail": "Godot screenshots not integrated",
                           "files": []}
        elif not args.unity_path:
            gate = unity_gate(project, None)
            runtime_gate = runtime_smoke_gate(project, None)
        elif changed_cs or pass_no in checkpoints or stopping:
            gate = unity_gate(project, args.unity_path,
                              args.unity_timeout)
            runtime_gate = (
                runtime_smoke_gate(project, args.unity_path,
                                   args.unity_timeout)
                if gate.get("status") == "pass"
                else {"status": "not_run_compile_failed"})
        else:
            gate = {"status": "not_run_no_cs_changes"}
            runtime_gate = {"status": "not_run_no_cs_changes"}
        screenshots = screenshots if engine == "godot" else (
            capture_screenshots(project, out, pass_no, args.unity_path,
                                args.unity_timeout)
            if pass_no in checkpoints or stopping
            else {"status": "not_run_this_pass", "files": []})
        now_files = project_files(project)
        diff = sum(len(list(difflib.unified_diff(
            prev_files.get(k, "").splitlines(),
            now_files.get(k, "").splitlines(), lineterm="")))
            for k in set(now_files) | set(prev_files))
        regressions = [c for c in result["checks"] if prev
                       and prev["checks"][c] and not result["checks"][c]]
        entry = {"pass": pass_no,
                 "checkpoint": pass_no in checkpoints or stopping,
                 "passed": result["passed"], "total": result["total"],
                 "checks": result["checks"], "unity_gate": gate,
                 "runtime_gate": runtime_gate,
                 "screenshots": screenshots,
                 "files": result["files"], "bytes": result["bytes"],
                 "changed": changed, "diff_lines": diff,
                 "regressions": regressions, "usage": usage,
                 "elapsed_s": round(time.time() - started, 1),
                 "notes": manifest["notes"],
                 "repairs": repairs,
                 "salvaged": manifest.get("salvaged"),
                 "done": manifest.get("done", False),
                 "summary": manifest.get("summary", "")}
        if assisted:
            entry["assets"] = asset_result
        history.append(entry)
        (out / f"pass-{pass_no:02d}.json").write_text(
            json.dumps(entry, indent=2))
        print(f"pass {pass_no}: {result['passed']}/{result['total']} "
              f"unity={gate['status']} runtime={runtime_gate['status']} "
              f"files={result['files']}")
        if stopping:
            break
        fb = feedback(pass_no, result, gate, prev, runtime_gate)
        if assisted and asset_result:
            fb += (f"\nAsset script {asset_result.get('script')}: "
                   f"{asset_result['status']} "
                   f"({len(asset_result.get('files') or [])} files, "
                   f"{asset_result.get('bytes', 0)} bytes)")
            if asset_result["status"] not in ("ok", "no_script"):
                fb += (f"\nAsset stderr tail: "
                       f"{asset_result.get('stderr_tail', '')[-500:]}")
        current = "\n\n".join(f"--- {k} ---\n{v}"
                               for k, v in sorted(now_files.items()))
        messages = messages[:2] + [
            {"role": "user",
             "content": fb + "\n\nCurrent project files:\n" + current}]
        prev, prev_files = result, now_files
    final = history[-1]
    report = {
        "suite": SUITE, "version": VERSION,
        "layer": "layer2_finalist_verification_not_screening",
        "label": args.label, "model": args.model, "theme": theme,
        "track": theme, "track_id": track_id_value, "engine": engine,
        "assisted": assisted,
        "status": "complete",
        "declaration": declaration,
        "declaration_raw": declaration_raw,
        "temperature": args.temperature, "passes": args.passes,
        "max_tokens": args.max_tokens,
        "checkpoints": sorted({c for c in checkpoints
                               if c <= final["pass"]} | {final["pass"]}),
        "history": history,
        "passes_used": final["pass"], "stop_reason": stop_reason,
        "planned_passes": declaration["chosen_passes"]
                          if theme in _FREE_LIKE and declaration else args.passes,
        "passes_ceiling": args.passes,
        "plan_vs_actual": {
            "milestones_declared": (
                declaration["plan"]
                if theme in _FREE_LIKE and declaration
                else declaration["milestones"] if declaration else None),
            "chosen_passes_requested": (
                declaration["chosen_passes_requested"]
                if theme in _FREE_LIKE and declaration else None),
            "passes_clamped": (
                declaration["passes_clamped"]
                if theme in _FREE_LIKE and declaration else False),
            "planned_passes": (
                declaration["chosen_passes"]
                if theme in _FREE_LIKE and declaration else args.passes),
            "systems_declared": (
                declaration.get("systems") if declaration else None),
            "style_plan_declared": (
                declaration.get("style_plan") if declaration else None),
            "file_plan_declared": (
                declaration.get("file_plan") if declaration else None),
            "files_actual": sorted(project_files(project).keys()),
            "passes_used": final["pass"],
            "stop_reason": stop_reason,
            "done_summary": final.get("summary", "")},
        "best_pass": best_pass, "best_passed": best_passed,
        "best_project": "best-project",
        "resumed": resumed, "resumed_from_pass": resumed_from_pass,
        "best_checks": best_checks,
        "repair_count": sum(1 for e in history for r in e.get("repairs", [])
                            if not r.get("ok") and not r.get("salvaged")),
        "salvage_count": sum(1 for e in history if e.get("salvaged")),
        "asset_run_count": sum(1 for e in history if e.get("assets")),
        "asset_runs": [e["assets"] for e in history if e.get("assets")],
        "final_passed": final["passed"], "total": final["total"],
        "unity_gate": final["unity_gate"],
        "runtime_gate": final["runtime_gate"],
        "screenshots": [
            {"pass": e["pass"], "status": e["screenshots"]["status"],
             "files": e["screenshots"].get("files", [])}
            for e in history if e.get("screenshots")],
        "visual_judge": None,
        "provenance": _provenance(args, theme, engine, track_id_value, assisted),
    }
    (out / "checks.json").write_text(json.dumps(report, indent=2))
    if getattr(args, "publish", False):
        report["publish"] = publish_best(out, report)
        (out / "checks.json").write_text(json.dumps(report, indent=2))
        pub = report["publish"]
        print("publish: " + (str(pub.get("pr")) if pub["ok"]
                             else (pub.get("error") or "failed")))
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", default="http://127.0.0.1:8080/v1")
    ap.add_argument("--model", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--passes", type=int, default=20)
    ap.add_argument("--theme", default="medieval",
                    choices=("medieval", "scifi", "free", "companion"),
                    help="medieval/scifi assigned RPG tracks (33 checks) "
                         "or free: model invents any game (own generic "
                         "denominator, never blended); include in --label")
    ap.add_argument("--track", default=None,
                    choices=tuple(TRACKS),
                    help="explicit track alias: 1u/2u/3u Unity, 1g/2g/3g "
                         "Godot, 4u/5u/6u + 4g/5g/6g assisted (tool execution), "
                         "7u/7g + 8u/8g companion (focus-companion raising sim). "
                         "Overrides --theme/--engine")
    ap.add_argument("--engine", default="unity", choices=("unity", "godot"),
                    help="engine when --track is not given (default unity)")
    ap.add_argument("--assisted", action="store_true",
                    help="assisted variant (4u/5u/6u, 4g/5g/6g): harness "
                         "executes tools/generate_assets.py (Blender) "
                         "and/or tools/generate_images.py (Python) "
                         "headlessly after each pass")
    ap.add_argument("--godot-path", default=None,
                    help="Godot binary; enables headless import gate "
                         "on godot tracks")
    ap.add_argument("--godot-timeout", type=int, default=600)
    ap.add_argument("--blender-bin", default=None,
                    help="Blender binary for assisted tracks "
                         "(default: PATH, then flatpak org.blender.Blender)")
    ap.add_argument("--asset-timeout", type=int, default=180,
                    help="per-pass asset script timeout seconds (assisted)")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--max-tokens", type=int, default=65536,
                    help="per-reply output cap; 32K truncates the file "
                         "manifest mid-JSON on large passes")
    ap.add_argument("--backend", default="rustingstrata")
    ap.add_argument("--ctx", default="128k")
    ap.add_argument("--kv", default="q4")
    ap.add_argument("--harness", default="minimal",
                    choices=("minimal", "full"))
    ap.add_argument("--unity-path", default=None,
                    help="Unity Editor binary; enables batchmode gate")
    ap.add_argument("--unity-timeout", type=int, default=1800)
    ap.add_argument("--no-arch-declaration", dest="arch_declaration",
                    action="store_false",
                    help="assigned tracks: skip the short architecture "
                         "declaration pre-pass (default: enabled)")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--no-push", action="store_true",
                    help="do not publish the best project to "
                         "Project-AGi/rnd_lab (default: publish a branch+PR)")
    args = ap.parse_args(argv)
    if args.passes < 1:
        ap.error("--passes must be >= 1")
    args.publish = not args.no_push
    report = run(args)
    print(f"final {report['final_passed']}/{report['total']} "
          f"best pass {report['best_pass']} "
          f"({report['best_passed']}/{report['total']}) "
          f"passes_used={report['passes_used']} "
          f"stop={report['stop_reason']} "
          f"unity={report['unity_gate']['status']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
