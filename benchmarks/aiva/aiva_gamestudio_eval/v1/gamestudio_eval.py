#!/usr/bin/env python3
"""AIVA GameStudio eval v1 -- many-pass Unity vertical slice.

Layer-2 / finalist verification, NOT screening. The model builds a small
storybook medieval fantasy RPG vertical slice in Unity over several
passes: free-roam exploration with separate ATB-style battle scenes.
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
import time
import urllib.request
from pathlib import Path

SUITE = "aiva_gamestudio_eval"
VERSION = "v1"
HERE = Path(__file__).resolve().parent
SEED = HERE / "seed"

MAX_FILES_PER_PASS = 40
MAX_FILE_BYTES = 200_000
MAX_PASS_BYTES = 1_500_000
MAX_PROJECT_BYTES = 600_000
ALLOWED_ROOTS = ("Assets/", "docs/", "tools/")
ALLOWED_FILES = ("README.md",)
ALLOWED_SUFFIXES = (".cs", ".md", ".json", ".txt", ".py", ".shader",
                    ".mat", ".meta", ".uxml", ".uss", ".asmdef")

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
               "pokemon", "mario", "gandalf", "hogwarts", "middle-earth",
               "dark souls", "elden ring", "materia", "midgar", "shinra",
               "mako", "sephiroth")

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

Reply with ONLY a JSON object, no markdown fence:
{"files": {"Assets/Scripts/PlayerController.cs": "<full file content>", ...},
 "delete": ["Assets/Scripts/Old.cs"], "notes": "<one line>"}
Paths must be under Assets/, docs/, tools/, or README.md. Each pass you may
send only changed/new files; unchanged files persist. Keep the whole
project under 600KB of text. Include README.md with controls and how to
build. No TODOs, no placeholders, no stub methods: every system above must
be implemented, not sketched."""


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

Reply with ONLY a JSON object, no markdown fence:
{"files": {"Assets/Scripts/PlayerController.cs": "<full file content>", ...},
 "delete": ["Assets/Scripts/Old.cs"], "notes": "<one line>"}
Paths must be under Assets/, docs/, tools/, or README.md. Each pass you may
send only changed/new files; unchanged files persist. Keep the whole
project under 600KB of text. Include README.md with controls and how to
build. No TODOs, no placeholders, no stub methods: every system above must
be implemented, not sketched."""

PROMPTS = {"medieval": PROMPT, "scifi": PROMPT_SCIFI}


def validate_path(path: str) -> str:
    p = path.replace("\\", "/").strip()
    if not p or p.startswith("/") or ".." in p.split("/"):
        raise ValueError(f"unsafe path: {path!r}")
    if p not in ALLOWED_FILES and not p.startswith(ALLOWED_ROOTS):
        raise ValueError(f"path outside allowlist: {path!r}")
    if Path(p).suffix.lower() not in ALLOWED_SUFFIXES:
        raise ValueError(f"suffix not allowed: {path!r}")
    return p


def parse_manifest(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-z]*\n|```$", "", text, flags=re.M).strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in reply")
    data = json.loads(text[start:end + 1])
    files = data.get("files")
    if not isinstance(files, dict) or not files:
        raise ValueError("manifest needs a non-empty 'files' object")
    if len(files) > MAX_FILES_PER_PASS:
        raise ValueError(f"too many files: {len(files)} > {MAX_FILES_PER_PASS}")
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
            "notes": str(data.get("notes", ""))[:500]}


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


def _system(files: dict, check: str) -> bool:
    words = SYSTEM_KEYWORDS[check]
    blob = "\n".join(v for k, v in files.items()
                     if k.endswith(".cs")).lower()
    names = " ".join(files).lower()
    hits = sum(1 for w in words if w in blob or w in names)
    return hits >= 2


def run_checks(project: Path) -> dict:
    files = project_files(project)
    cs = {k: v for k, v in files.items() if k.endswith(".cs")}
    blob = "\n".join(files.values())
    low = blob.lower()
    builder = next((v for k, v in cs.items()
                    if "scenebuilder" in k.lower().replace("_", "")), "")
    readme = files.get("README.md", "")
    total_bytes = sum(len(v.encode()) for v in files.values())

    def syntax_ok() -> bool:
        if not cs:
            return False
        for src in cs.values():
            stripped = re.sub(r'"(?:\\.|[^"\\])*"', '""', src)
            stripped = re.sub(r"//.*", "", stripped)
            if stripped.count("{") != stripped.count("}"):
                return False
            if "class " not in src and "struct " not in src \
                    and "enum " not in src and "interface " not in src:
                return False
        return True

    checks = {
        "project_structure": all((project / d).is_dir() for d in
                                 ("Assets", "Packages", "ProjectSettings")),
        "packages_manifest": (project / "Packages/manifest.json").is_file(),
        "scene_builder_present": bool(builder) and "static" in builder
                                 and "build" in builder.lower(),
        "scene_builder_referenced": "scenebuilder" in readme.lower()
                                    or "menuitem" in builder.lower(),
        "procedural_world": bool(builder) and _has(
            {"b": builder}, "createprimitive", "gameobject.createprimitive")
            and "material" in builder.lower(),
        # Same 3-area structure either theme: town / wild-or-industrial /
        # dungeon. Theme changes nouns, not the denominator.
        "world_areas": (
            any(w in low for w in ("village", "district", "city"))
            and any(w in low for w in ("forest", "factory", "slums"))
            and any(w in low for w in ("ruin", "reactor"))),
        "npc_dialogue": _system(files, "npc_dialogue")
                        and low.count("npc") >= 2,
        "save_roundtrip_logic": _has(files, "jsonutility.tojson",
                                     "serialize", "savegame")
                                and _has(files, "jsonutility.fromjson",
                                         "deserialize", "loadgame"),
        "no_placeholder_todo": not re.search(
            r"\b(TODO|FIXME|placeholder|lorem ipsum|not implemented)\b",
            blob, re.I),
        "no_external_urls": not re.search(r"https?://", blob),
        "no_copyrighted_names": not any(
            re.search(r"\b" + re.escape(w) + r"\b", low)
            for w in COPYRIGHTED),
        "csharp_syntax_sanity": syntax_ok(),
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
        checks[name] = _system(files, name)
    # All-of checks: keyword presence of one word is not a system.
    cs_low = "\n".join(cs.values()).lower()
    checks["battle_commands"] = all(
        w in cs_low for w in ("attack", "defend", "flee")) and any(
        w in cs_low for w in ("ability", "magic")) and "item" in cs_low
    checks["boss_encounter"] = _system(files, "boss_encounter") and \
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
            "files": len(files), "bytes": total_bytes}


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
        ok = proc.returncode == 0 and not errors
        return {"status": "pass" if ok else "fail",
                "returncode": proc.returncode,
                "compile_errors": errors,
                "detail": "Unity batchmode SceneBuilder.Build"}
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"status": "fail", "detail": f"unity run failed: {e}"}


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
    return data["choices"][0]["message"]["content"], data.get("usage", {})


def feedback(pass_no: int, result: dict, gate: dict,
             prev: dict | None) -> str:
    lines = [f"Pass {pass_no} automated checks "
             f"({result['passed']}/{result['total']}):"]
    for cid in CHECK_IDS:
        lines.append(f"- {cid}: {'pass' if result['checks'][cid] else 'fail'}")
    if prev:
        regressed = [c for c in CHECK_IDS
                     if prev["checks"][c] and not result["checks"][c]]
        if regressed:
            lines.append("Regressed since last pass: " + ", ".join(regressed))
    if gate["status"] == "fail" and gate.get("compile_errors"):
        lines.append("Unity compile errors:")
        lines += gate["compile_errors"]
    lines.append("Fix failing checks and improve the game. Reply with the "
                 "same JSON manifest format, changed files only.")
    return "\n".join(lines)


def run(args, chat_fn=chat) -> dict:
    out = Path(args.output)
    project = out / "project"
    if project.exists() and not args.resume:
        raise SystemExit(f"{project} exists; use --resume or new --output")
    if not project.exists():
        shutil.copytree(SEED, project)
    out.mkdir(parents=True, exist_ok=True)
    checkpoints = sorted({c for c in (1, 5, 10, args.passes)
                          if c <= args.passes})
    history, prev, prev_files = [], None, {}
    best_passed, best_pass = -1, None
    no_gain_streak = regression_streak = 0
    stop_reason = "completed_budget"
    theme = getattr(args, "theme", "medieval")
    messages = [{"role": "system",
                 "content": "You are a game developer building a Unity game."},
                {"role": "user", "content": PROMPTS[theme]}]
    for pass_no in range(1, args.passes + 1):
        started = time.time()
        reply, usage = chat_fn(args.base_url, args.model, messages,
                               args.temperature, args.max_tokens)
        (out / f"pass-{pass_no:02d}-reply.txt").write_text(reply)
        manifest = parse_manifest(reply)
        changed = apply_manifest(project, manifest)
        result = run_checks(project)
        if result["passed"] > best_passed:
            best_passed, best_pass = result["passed"], pass_no
            no_gain_streak = regression_streak = 0
            best_dir = out / "best-project"
            if best_dir.exists():
                shutil.rmtree(best_dir)
            shutil.copytree(project, best_dir)
        else:
            no_gain_streak += 1
            regression_streak = regression_streak + 1 \
                if result["passed"] < best_passed else 0
        stopping = pass_no == args.passes
        if regression_streak >= 2:
            stop_reason, stopping = "regression_2_passes", True
        elif no_gain_streak >= 3:
            stop_reason, stopping = "plateau_3_passes_no_gain", True
        gate = unity_gate(project, args.unity_path,
                          args.unity_timeout) \
            if pass_no in checkpoints or stopping \
            else {"status": "not_run_this_pass"}
        now_files = project_files(project)
        diff = sum(len(list(difflib.unified_diff(
            prev_files.get(k, "").splitlines(),
            now_files.get(k, "").splitlines(), lineterm="")))
            for k in set(now_files) | set(prev_files))
        regressions = [c for c in CHECK_IDS if prev
                       and prev["checks"][c] and not result["checks"][c]]
        entry = {"pass": pass_no,
                 "checkpoint": pass_no in checkpoints or stopping,
                 "passed": result["passed"], "total": result["total"],
                 "checks": result["checks"], "unity_gate": gate,
                 "files": result["files"], "bytes": result["bytes"],
                 "changed": changed, "diff_lines": diff,
                 "regressions": regressions, "usage": usage,
                 "elapsed_s": round(time.time() - started, 1),
                 "notes": manifest["notes"]}
        history.append(entry)
        (out / f"pass-{pass_no:02d}.json").write_text(
            json.dumps(entry, indent=2))
        print(f"pass {pass_no}: {result['passed']}/{result['total']} "
              f"unity={gate['status']} files={result['files']}")
        if stopping:
            break
        fb = feedback(pass_no, result, gate, prev)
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
        "temperature": args.temperature, "passes": args.passes,
        "checkpoints": sorted({c for c in checkpoints
                               if c <= final["pass"]} | {final["pass"]}),
        "history": history,
        "passes_used": final["pass"], "stop_reason": stop_reason,
        "best_pass": best_pass, "best_passed": best_passed,
        "best_project": "best-project",
        "final_passed": final["passed"], "total": final["total"],
        "unity_gate": final["unity_gate"],
        "visual_judge": None,
        "provenance": {"theme": theme, "base_url": args.base_url,
                       "backend": args.backend,
                       "ctx": args.ctx, "kv": args.kv,
                       "harness_level": args.harness,
                       "unity_path_given": bool(args.unity_path),
                       "runner_commit": os.environ.get("AIVA_RUNNER_COMMIT")},
    }
    (out / "checks.json").write_text(json.dumps(report, indent=2))
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", default="http://127.0.0.1:8080/v1")
    ap.add_argument("--model", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--passes", type=int, default=20)
    ap.add_argument("--theme", default="medieval",
                    choices=("medieval", "scifi"),
                    help="medieval storybook or sci-fi industrial track; "
                         "same systems and checks, include it in --label")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--max-tokens", type=int, default=32768)
    ap.add_argument("--backend", default="rustingstrata")
    ap.add_argument("--ctx", default="128k")
    ap.add_argument("--kv", default="q4")
    ap.add_argument("--harness", default="minimal",
                    choices=("minimal", "full"))
    ap.add_argument("--unity-path", default=None,
                    help="Unity Editor binary; enables batchmode gate")
    ap.add_argument("--unity-timeout", type=int, default=1800)
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args(argv)
    if args.passes < 1:
        ap.error("--passes must be >= 1")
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
