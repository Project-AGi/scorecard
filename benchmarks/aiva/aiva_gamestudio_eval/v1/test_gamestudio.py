import contextlib
import json, shutil, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import gamestudio_eval as gs

GOOD = {
 "Assets/Editor/SceneBuilder.cs": """
using UnityEditor; using UnityEngine;
public static class SceneBuilder {
  [MenuItem("Game/Build")] public static void Build() {
    var house = GameObject.CreatePrimitive(PrimitiveType.Cube);
    house.GetComponent<Renderer>().material = new Material(Shader.Find("Standard"));
    // village forest ruins, npc enemy pickup spawn points
  } }""",
 "Assets/Scripts/PlayerController.cs": """
using UnityEngine;
public class PlayerController : MonoBehaviour {
  CharacterController cc; public float health = 100;
  void Update() { var m = new Vector3(Input.GetAxis("Horizontal"), 0,
    Input.GetAxis("Vertical")); cc.Move(m); Attack(); }
  void Attack() { /* weapon hit damage */ }
  public void Die() { Respawn(); } public void Respawn() { health = 100; }
}""",
 "Assets/Scripts/CameraFollow.cs": """
using UnityEngine;
public class CameraFollow : MonoBehaviour {
  void LateUpdate() { Camera.main.transform.position =
    transform.position + new Vector3(0, 8, -10); } } // orbit thirdperson
""",
 "Assets/Scripts/NpcDialogue.cs": """
using UnityEngine;
public class NpcDialogue : MonoBehaviour {
  public string npcName; public string[] dialogue;
  public void Interact() { Talk(); } void Talk() { }
  // second npc uses same component with other dialogue
}""",
 "Assets/Scripts/Quest.cs": """
using UnityEngine;
public class Quest : MonoBehaviour {
  public bool accepted; public string objective; public int reward;
  public void Accept() { accepted = true; }
  public void Complete() { /* quest complete, victory, you win */ }
}""",
 "Assets/Scripts/Enemy.cs": """
using UnityEngine;
public class Enemy : MonoBehaviour {
  public float health = 30; public bool isBoss;
  public void EnemyTurn() { BattleAI(); }
  void BattleAI() { /* enemyActions targetParty */ }
  public void TakeDamage(float d) { health -= d; }
}
// ruinsBoss miniboss guards the ruins quest objective
""",
 "Assets/Scripts/Battle.cs": """
using UnityEngine;
public class Battle : MonoBehaviour {
  // battleArena encounter transitionToBattle returnToField, ATB turn order
  public enum Command { Attack, Ability, Magic, Item, Defend, Flee }
  public int xp; public int gold;
  public void Victory() { /* experience gold levelUp level up */ }
  public void UseItem(string item) { /* use item, consume potion */ }
}""",
 "Assets/Scripts/Party.cs": """
using UnityEngine;
public class Party : MonoBehaviour {
  // partyStatus statusMenu partyMenu, HP MP levels
  public void Equip(string weapon, string armor) { }
  public string equippedWeapon; public string equippedArmor;
}""",
 "Assets/Scripts/ShopInn.cs": """
using UnityEngine;
public class ShopInn : MonoBehaviour {
  public int gold;
  public void ShopBuy(string item, int price) { gold -= price; }
  public void ShopSell(string item, int price) { gold += price; }
  // shop buy sell price currency
  public void InnRest(int cost) { gold -= cost; HealParty(); }
  void HealParty() { /* inn rest stay, full heal restore HP MP, save point */ }
}""",
 "Assets/Scripts/Inventory.cs": """
using UnityEngine;
public class Inventory : MonoBehaviour {
  public System.Collections.Generic.List<string> inventory = new();
  public void Pickup(string item) { inventory.Add(item); Collect(item); }
  void Collect(string item) { }
}
[System.Serializable] public class SaveGame { public int gold; }
public static class SaveSystem {
  public static void Save(SaveGame s) {
    PlayerPrefs.SetString("save", JsonUtility.ToJson(s)); }
  public static SaveGame Load() {
    return JsonUtility.FromJson<SaveGame>(PlayerPrefs.GetString("save")); }
  public static void LoadGame() { Load(); }
}""",
 "Assets/Scripts/Hud.cs": """
using UnityEngine;
public class Hud : MonoBehaviour {
  // canvas hud healthbar quest objective, pause menu, start menu
  void Update() { }
}""",
 "README.md": ("# Emberfall Vale\n\nControls: WASD move, mouse orbit, "
   "E talk/interact, left click attack, Esc pause menu.\n"
   "Build: open in Unity, run Game > Build (SceneBuilder), press Play. "
   "Explore the village, forest and ruins, accept the quest, battle in "
   "the arena, shop, rest at the inn, equip gear, save and load.\n" * 2),
}


def make_project(tmp, files):
    proj = Path(tmp) / "project"
    shutil.copytree(gs.SEED, proj)
    gs.apply_manifest(proj, {"files": files, "delete": []})
    return proj


class TestTrackAliases(unittest.TestCase):
    def test_parse_track_aliases(self):
        self.assertEqual(gs.parse_track("1u"), ("medieval", "unity", False))
        self.assertEqual(gs.parse_track("2u"), ("scifi", "unity", False))
        self.assertEqual(gs.parse_track("3u"), ("free", "unity", False))
        self.assertEqual(gs.parse_track("4u"), ("medieval", "unity", True))
        self.assertEqual(gs.parse_track("1g"), ("medieval", "godot", False))
        self.assertEqual(gs.parse_track("2g"), ("scifi", "godot", False))
        self.assertEqual(gs.parse_track("3g"), ("free", "godot", False))
        self.assertEqual(gs.parse_track("4g"), ("medieval", "godot", True))
        self.assertEqual(gs.parse_track("5u"), ("scifi", "unity", True))
        self.assertEqual(gs.parse_track("6g"), ("free", "godot", True))
        self.assertEqual(gs.parse_track("7u"), ("companion", "unity", False))
        self.assertEqual(gs.parse_track("7g"), ("companion", "godot", False))
        self.assertEqual(gs.parse_track("8g"), ("companion", "godot", True))
        with self.assertRaises(ValueError):
            gs.parse_track("9u")

    def test_track_id_from_theme_and_engine(self):
        self.assertEqual(gs.track_id("medieval", "unity"), "1u")
        self.assertEqual(gs.track_id("medieval", "godot"), "1g")
        self.assertEqual(gs.track_id("free", "godot"), "3g")
        self.assertEqual(gs.track_id("medieval", "unity", True), "4u")
        self.assertEqual(gs.track_id("medieval", "godot", True), "4g")
        self.assertEqual(gs.track_id("scifi", "unity", True), "5u")
        self.assertEqual(gs.track_id("scifi", "godot", True), "5g")
        self.assertEqual(gs.track_id("free", "unity", True), "6u")
        self.assertEqual(gs.track_id("free", "godot", True), "6g")
        self.assertEqual(gs.track_id("companion", "unity"), "7u")
        self.assertEqual(gs.track_id("companion", "godot", True), "8g")

    def test_seed_dir_matches_engine(self):
        self.assertEqual(gs.seed_dir("unity"), gs.SEED)
        self.assertEqual(gs.seed_dir("godot"), gs.SEED_GODOT)

    def test_godot_code_suffix(self):
        self.assertEqual(gs.code_suffix("unity"), ".cs")
        self.assertEqual(gs.code_suffix("godot"), ".gd")

    def test_track_recorded_in_report(self):
        def fake_chat(*a):
            return json.dumps({"files": {"README.md": "# game\n"}}), {}
        t = tempfile.TemporaryDirectory()
        args = SimpleNamespace(
            output=str(Path(t.name) / "out"), resume=False, passes=1,
            base_url="http://x/v1", model="m", label="m-gs",
            theme="medieval", temperature=0.7, max_tokens=100,
            backend="mock", ctx="128k", kv="q4", harness="minimal",
            unity_path=None, unity_timeout=10, track="1g")
        try:
            report = gs.run(args, chat_fn=fake_chat)
            self.assertEqual(report["track_id"], "1g")
            self.assertEqual(report["engine"], "godot")
            self.assertEqual(report["theme"], "medieval")
        finally:
            t.cleanup()

    def test_godot_checks_use_gd_code(self):
        files = {
            "Assets/Scripts/SceneBuilder.gd": """
static func build() -> void:
    var m = MeshInstance3D.new()
    m.material = StandardMaterial3D.new()
    m.material.color = Color(1, 1, 1)
""",
            "README.md": "# SceneBuilder\n\nControls: WASD move, mouse orbit, E talk/interact, left click attack, Esc pause menu.\n",
        }
        with tempfile.TemporaryDirectory() as t:
            proj = Path(t) / "project"
            shutil.copytree(gs.SEED_GODOT, proj)
            gs.apply_manifest(proj, {"files": files, "delete": []})
            r = gs.run_checks(proj, engine="godot")
            self.assertEqual(r["total"], len(gs.CHECK_IDS))
            self.assertTrue(r["checks"]["scene_builder_present"])
            self.assertTrue(r["checks"]["procedural_world"])
            self.assertTrue(r["checks"]["packages_manifest"])
            self.assertTrue(r["checks"]["project_structure"])


class TestManifest(unittest.TestCase):
    def test_parse_and_write(self):
        m = gs.parse_manifest(json.dumps(
            {"files": {"Assets/Scripts/A.cs": "class A {}"}}))
        with tempfile.TemporaryDirectory() as t:
            proj = make_project(t, m["files"])
            self.assertTrue((proj / "Assets/Scripts/A.cs").exists())

    def test_traversal_blocked(self):
        for bad in ("../evil.cs", "Assets/../../evil.cs", "/etc/x.cs",
                    "ProjectSettings/x.cs", "Assets/x.exe"):
            with self.assertRaises(ValueError):
                gs.parse_manifest(json.dumps({"files": {bad: "x"}}))

    def test_caps(self):
        big = {"Assets/Scripts/A.cs": "x" * (gs.MAX_FILE_BYTES + 1)}
        with self.assertRaises(ValueError):
            gs.parse_manifest(json.dumps({"files": big}))

    def test_fenced_reply(self):
        m = gs.parse_manifest("```json\n" + json.dumps(
            {"files": {"README.md": "hi"}}) + "\n```")
        self.assertIn("README.md", m["files"])


class TestGodotAndAssisted(unittest.TestCase):
    def test_godot_prompts_have_no_unity_residue(self):
        for theme in ("medieval", "scifi", "free", "companion"):
            text = gs.prompt_for(theme, "godot")
            for bad in ("Unity", "C#", ".cs", "SceneBuilder"):
                self.assertNotIn(bad, text, f"{theme}: {bad}")
            self.assertIn("GDScript", text)
            self.assertIn("project.godot", text)
            self.assertNotIn("generate_assets", text)
        decl = gs.declaration_prompt_for("godot")
        self.assertNotIn("Unity", decl)
        self.assertIn("Godot 4.x", decl)

    def test_companion_declaration_prompt_constrains_brief(self):
        # Regression: the 7g declaration once used the free prompt ("Any
        # genre at all"), so inkling declared a dungeon roguelite and the
        # build prompt then built that instead of a companion sim.
        for engine in ("unity", "godot"):
            text = " ".join(
                gs.declaration_prompt_for(engine, "companion").split())
            self.assertIn("focus-companion raising simulation", text)
            self.assertIn("MUST be a focus-companion raising simulation",
                          text)
            self.assertIn("at least three growth stats", text)
            self.assertIn("Pomodoro-style focus timer", text)
            self.assertIn("at least three dialogue arcs", text)
            self.assertIn("at least three personality paths", text)
            self.assertIn("at least two endings", text)
            self.assertIn("to-do list", text)
            self.assertIn("save/load", text)
            self.assertNotIn("Any genre at all", text)
        godot = gs.declaration_prompt_for("godot", "companion")
        for bad in ("Unity", "C#", ".cs"):
            self.assertNotIn(bad, godot)
        self.assertIn("Godot 4.x", godot)
        # Free declaration stays unconstrained (byte-identical base).
        self.assertIn("Any genre at all", gs.declaration_prompt_for("unity"))
        self.assertEqual(gs.declaration_prompt_for("unity"),
                         gs.DECLARATION_PROMPT)
        self.assertEqual(gs.declaration_prompt_for("unity", "companion"),
                         gs.DECLARATION_PROMPT_COMPANION)

    def test_unity_prompts_unchanged(self):
        for theme in ("medieval", "scifi", "free", "companion"):
            self.assertIn("Unity", gs.prompt_for(theme, "unity"))
        self.assertEqual(gs.prompt_for("medieval", "unity"),
                         gs.PROMPTS["medieval"])

    def test_assisted_prompt_adds_tool_contract(self):
        for engine in ("unity", "godot"):
            for theme in ("medieval", "scifi", "free", "companion"):
                text = gs.prompt_for(theme, engine, assisted=True)
                self.assertIn("tools/generate_assets.py", text)
                self.assertIn("tools/generate_images.py", text)
                self.assertIn("Assisted tools", text)

    def test_godot_builder_without_static_passes(self):
        files = {
            "Assets/Scripts/scene_builder.gd":
                "func build() -> void:\n    print('built')\n",
            "README.md": "# SceneBuilder\n\nControls: WASD move, E interact.\n",
        }
        with tempfile.TemporaryDirectory() as t:
            proj = Path(t) / "project"
            shutil.copytree(gs.SEED_GODOT, proj)
            gs.apply_manifest(proj, {"files": files, "delete": []})
            r = gs.run_checks(proj, engine="godot")
            self.assertTrue(r["checks"]["scene_builder_present"])

    def test_execute_asset_script_with_fake_blender(self):
        with tempfile.TemporaryDirectory() as t:
            proj = Path(t) / "project"
            (proj / "tools").mkdir(parents=True)
            (proj / "tools" / "generate_assets.py").write_text(
                "import sys\nfrom pathlib import Path\n"
                "root = Path(sys.argv[1])\n"
                "out = root / 'Assets' / 'Generated' / 'hello.txt'\n"
                "out.parent.mkdir(parents=True, exist_ok=True)\n"
                "out.write_text('generated\\n')\n")
            fake = Path(t) / "fake_blender.py"
            fake.write_text(
                "#!/usr/bin/env python3\n"
                "import sys\n"
                "args = sys.argv[1:]\n"
                "script = args[args.index('--python') + 1]\n"
                "root = args[args.index('--') + 1]\n"
                "sys.argv = [script, root]\n"
                "exec(compile(open(script).read(), script, 'exec'))\n")
            fake.chmod(0o755)
            args = SimpleNamespace(blender_bin=str(fake), asset_timeout=30)
            result = gs.execute_asset_script(proj, args)
            self.assertEqual(result["status"], "ok", result)
            self.assertEqual(result["files"],
                             [{"file": "Assets/Generated/hello.txt",
                               "bytes": 10}])
            self.assertTrue(
                (proj / "Assets" / "Generated" / "hello.txt").exists())

    def test_execute_asset_script_missing_script(self):
        with tempfile.TemporaryDirectory() as t:
            proj = Path(t) / "project"
            proj.mkdir()
            args = SimpleNamespace(blender_bin="/bin/true", asset_timeout=5)
            self.assertEqual(
                gs.execute_asset_script(proj, args)["status"], "no_script")

    def test_execute_image_and_combined_scripts(self):
        with tempfile.TemporaryDirectory() as t:
            proj = Path(t) / "project"
            (proj / "tools").mkdir(parents=True)
            (proj / "tools" / "generate_images.py").write_text(
                "import sys\nfrom pathlib import Path\n"
                "root = Path(sys.argv[-1])\n"
                "out = root / 'Assets' / 'Generated' / 'img.txt'\n"
                "out.parent.mkdir(parents=True, exist_ok=True)\n"
                "out.write_text('img\\n')\n")
            args = SimpleNamespace(asset_timeout=30)
            result = gs.execute_assisted_scripts(proj, args)
            self.assertIsNotNone(result)
            self.assertEqual(result["status"], "ok", result)
            self.assertEqual(result["script"], "tools/generate_images.py")
            self.assertEqual(result["files"],
                             [{"file": "Assets/Generated/img.txt",
                               "bytes": 4}])
            self.assertEqual(len(result["runs"]), 1)

    def test_godot_gate(self):
        with tempfile.TemporaryDirectory() as t:
            ok_bin = Path(t) / "godot-ok"
            ok_bin.write_text("#!/bin/sh\nexit 0\n")
            ok_bin.chmod(0o755)
            bad_bin = Path(t) / "godot-bad"
            bad_bin.write_text(
                "#!/bin/sh\necho 'SCRIPT ERROR: broken' \nexit 1\n")
            bad_bin.chmod(0o755)
            proj = Path(t) / "project"
            proj.mkdir()
            self.assertEqual(
                gs.godot_gate(proj, None)["status"], "not_integrated")
            self.assertEqual(
                gs.godot_gate(proj, str(ok_bin), 30)["status"], "pass")
            bad = gs.godot_gate(proj, str(bad_bin), 30)
            self.assertEqual(bad["status"], "fail")
            self.assertTrue(bad["errors"])


    def test_companion_7g_run_end_to_end(self):
        decl = dict(DECL, chosen_passes=1)
        manifest = {"files": {
            "Assets/Scripts/scene_builder.gd":
                "extends Node\n\nstatic func build() -> void:\n"
                "    pass  # timer focus stats dialogue choice ending\n",
            "Assets/Scripts/main.gd":
                "extends Node\n# Pomodoro timer, focus pause restart, "
                "settings, save load, to-do list, habit tracker\n"
                "func _ready() -> void:\n    pass\n",
            "README.md": "# Companion\n\nControls: WASD move, E talk, "
                         "Space start/pause timer. Settings and save.\n",
        }, "delete": [], "notes": "companion skeleton"}
        replies = [json.dumps(decl), json.dumps(manifest)]
        seen = []
        seen_max_tokens = []

        def fake_chat(*a):
            seen.append(a[2] if len(a) > 2 else None)
            seen_max_tokens.append(a[4] if len(a) > 4 else None)
            return replies.pop(0), {}

        with tempfile.TemporaryDirectory() as t:
            args = SimpleNamespace(
                output=str(Path(t) / "out"), resume=False, passes=20,
                base_url="http://x/v1", model="m", label="m-gs-7g",
                theme="companion", engine="godot", track="7g",
                temperature=0.7, max_tokens=1000, backend="mock",
                ctx="128k", kv="q4", harness="minimal",
                unity_path=None, unity_timeout=10, godot_path=None,
                godot_timeout=30, arch_declaration=False, publish=False)
            report = gs.run(args, chat_fn=fake_chat)
            self.assertEqual(report["track_id"], "7g")
            self.assertEqual(report["theme"], "companion")
            self.assertEqual(report["engine"], "godot")
            self.assertEqual(report["total"], len(gs.FREE_CHECK_IDS))
            self.assertEqual(report["declaration"]["title"], DECL["title"])
            self.assertEqual(report["status"], "complete")
            # The declaration call must use the companion-constrained
            # prompt, not the free "any genre" prompt.
            self.assertTrue(seen and seen[0])
            decl_prompt = seen[0][-1]["content"]
            self.assertIn("focus-companion raising simulation", decl_prompt)
            self.assertNotIn("Any genre at all", decl_prompt)
            # Thinking models burn the declaration reply on reasoning;
            # the cap must leave room for reasoning + the JSON itself.
            self.assertEqual(seen_max_tokens[0],
                             gs.DECLARATION_MAX_TOKENS)
            self.assertGreaterEqual(gs.DECLARATION_MAX_TOKENS, 8192)

    def test_assisted_4g_run_records_assets_and_provenance(self):
        with tempfile.TemporaryDirectory() as t:
            fake = Path(t) / "fake_blender.py"
            fake.write_text(
                "#!/usr/bin/env python3\nimport sys\nargs = sys.argv[1:]\n"
                "script = args[args.index('--python') + 1]\n"
                "root = args[args.index('--') + 1]\n"
                "sys.argv = [script, root]\n"
                "exec(compile(open(script).read(), script, 'exec'))\n")
            fake.chmod(0o755)
            manifest = {"files": {
                "Assets/Scripts/scene_builder.gd":
                    "extends Node\n\nstatic func build() -> void:\n"
                    "    print('built')\n",
                "tools/generate_assets.py":
                    "import sys\nfrom pathlib import Path\n"
                    "root = Path(sys.argv[1])\n"
                    "out = root / 'Assets' / 'Generated' / 'hello.txt'\n"
                    "out.parent.mkdir(parents=True, exist_ok=True)\n"
                    "out.write_text('generated\\n')\n",
                "README.md": "# Game\n\nControls: WASD move, E talk.\n",
            }, "delete": [], "notes": "test"}

            def fake_chat(*a):
                return json.dumps(manifest), {}

            args = SimpleNamespace(
                output=str(Path(t) / "out"), resume=False, passes=1,
                base_url="http://x/v1", model="m", label="m-gs-4g",
                theme="medieval", engine="godot", assisted=True,
                track="4g", temperature=0.7, max_tokens=1000,
                backend="mock", ctx="128k", kv="q4", harness="minimal",
                unity_path=None, unity_timeout=10, godot_path=None,
                godot_timeout=30, blender_bin=str(fake), asset_timeout=30,
                arch_declaration=False, publish=False)
            report = gs.run(args, chat_fn=fake_chat)
            self.assertEqual(report["track_id"], "4g")
            self.assertTrue(report["assisted"])
            self.assertTrue(report["provenance"]["assisted"])
            self.assertEqual(report["asset_runs"][0]["status"], "ok")
            gen = (Path(args.output) / "best-project" / "Assets"
                   / "Generated" / "hello.txt")
            self.assertTrue(gen.exists())
            self.assertEqual(report["asset_run_count"], 1)


class TestChecks(unittest.TestCase):
    def test_good_project_passes_all(self):
        with tempfile.TemporaryDirectory() as t:
            r = gs.run_checks(make_project(t, GOOD))
            failed = [k for k, v in r["checks"].items() if not v]
            self.assertEqual(failed, [])
            self.assertEqual(r["total"], len(gs.CHECK_IDS))

    def test_empty_project_fixed_denominator(self):
        with tempfile.TemporaryDirectory() as t:
            r = gs.run_checks(make_project(t, {}))
            self.assertEqual(r["total"], len(gs.CHECK_IDS))
            self.assertLess(r["passed"], r["total"])

    def test_placeholder_and_url_fail(self):
        files = dict(GOOD)
        files["Assets/Scripts/PlayerController.cs"] += \
            "\n// TODO fetch https://example.com\n"
        with tempfile.TemporaryDirectory() as t:
            r = gs.run_checks(make_project(t, files))
            self.assertFalse(r["checks"]["no_placeholder_todo"])
            self.assertFalse(r["checks"]["no_external_urls"])

    def test_missing_battle_and_shop_fail_specific_checks(self):
        files = {k: v for k, v in GOOD.items()
                 if "Battle" not in k and "ShopInn" not in k
                 and "Party" not in k}
        with tempfile.TemporaryDirectory() as t:
            r = gs.run_checks(make_project(t, files))
            for cid in ("battle_scene", "battle_commands",
                        "battle_rewards", "shop", "inn_rest",
                        "equipment", "party_status"):
                self.assertFalse(r["checks"][cid], cid)
            self.assertEqual(r["total"], 33)

    def test_prompt_ff9_feel_no_copyrighted_names(self):
        low = gs.PROMPT.lower()
        for w in ("storybook", "chibi", "battle arena", "atb",
                  "shop", "inn", "boss", "defend", "flee"):
            self.assertIn(w, low)
        self.assertNotIn("final fantasy", low)

    def test_unity_gate_not_integrated(self):
        g = gs.unity_gate(Path("/tmp"), None)
        self.assertEqual(g["status"], "not_integrated")


def run_replies(replies, passes=20):
    queue = [json.dumps({"files": r}) for r in replies]
    def fake_chat(*a):
        return queue.pop(0), {"total_tokens": 10}
    t = tempfile.TemporaryDirectory()
    args = SimpleNamespace(
        output=str(Path(t.name) / "out"), resume=False, passes=passes,
        base_url="http://x/v1", model="m", label="m-gs",
        temperature=0.7, max_tokens=100, backend="mock",
        ctx="128k", kv="q4", harness="minimal",
        unity_path=None, unity_timeout=10)
    return t, gs.run(args, chat_fn=fake_chat)


class TestGatesAndScreenshots(unittest.TestCase):
    def _run(self, replies, passes=2, unity_path=None, arch=False,
             gate=None, runtime=None, screenshots=None):
        queue = list(replies)
        def fake_chat(*a):
            return queue.pop(0), {"total_tokens": 10}
        t = tempfile.TemporaryDirectory()
        args = SimpleNamespace(
            output=str(Path(t.name) / "out"), resume=False, passes=passes,
            base_url="http://x/v1", model="m", label="m-gs",
            theme="medieval", temperature=0.7, max_tokens=100,
            backend="mock", ctx="128k", kv="q4", harness="minimal",
            unity_path=unity_path, unity_timeout=10,
            arch_declaration=arch)
        patches = [mock.patch.object(
            gs, "unity_gate",
            return_value=gate
            or {"status": "pass", "compile_error_details": []})]
        if unity_path:
            patches.append(mock.patch.object(
                gs, "runtime_smoke_gate",
                return_value=runtime
                or {"status": "pass", "runtime_errors": []}))
        patches.append(mock.patch.object(
            gs, "capture_screenshots",
            return_value=screenshots
            or {"status": "pass", "files": []}))
        with contextlib.ExitStack() as stack:
            for p in patches:
                stack.enter_context(p)
            report = gs.run(args, chat_fn=fake_chat)
        return t, report


    def test_unity_gate_runs_on_cs_change_off_checkpoint(self):
        calls = {"n": 0}
        def fake_gate(project, unity_path, timeout=1800):
            calls["n"] += 1
            return {"status": "pass", "compile_error_details": []}
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "out"
            keys = list(GOOD)
            seq = [{k: GOOD[k] for k in keys[:3]},
                   {k: GOOD[k] for k in keys[3:6]},
                   GOOD]
            calls["chat"] = 0
            def fake_chat(*a):
                calls["chat"] += 1
                return json.dumps({"files": seq[calls["chat"] - 1]}), {}
            args = SimpleNamespace(
                output=str(out), resume=False, passes=3,
                base_url="http://x/v1", model="m", label="m-gs",
                theme="medieval", temperature=0.7, max_tokens=100,
                backend="mock", ctx="128k", kv="q4", harness="minimal",
                unity_path="/fake/unity", unity_timeout=10,
                arch_declaration=False)
            with mock.patch.object(gs, "unity_gate", fake_gate), \
                 mock.patch.object(gs, "runtime_smoke_gate",
                                   return_value={"status": "pass",
                                                 "runtime_errors": []}), \
                 mock.patch.object(gs, "capture_screenshots",
                                   return_value={"status": "pass",
                                                 "files": []}):
                report = gs.run(args, chat_fn=fake_chat)
            self.assertEqual(calls["n"], 3)
            self.assertEqual(report["history"][1]["unity_gate"]["status"],
                             "pass")

    def test_runtime_gate_not_run_without_unity(self):
        t, report = self._run([json.dumps({"files": GOOD})], passes=1)
        with t:
            self.assertEqual(report["runtime_gate"]["status"],
                             "not_integrated")

    def test_screenshots_recorded_at_checkpoint_only(self):
        t, report = self._run(
            [json.dumps({"files": GOOD}), json.dumps({"files": GOOD})],
            passes=2,
            screenshots={"status": "pass", "files": ["screenshots/x.png"]})
        with t:
            self.assertEqual(len(report["screenshots"]), 2)
            self.assertEqual(report["screenshots"][0]["files"],
                             ["screenshots/x.png"])

    def test_compile_errors_are_structured_and_fed_back(self):
        log = ("Assets/Scripts/Player.cs(12,34): error CS1003: "
               "Syntax error, ',' expected\n")
        details = gs.parse_compile_errors(log)
        self.assertEqual(details[0]["file"], "Assets/Scripts/Player.cs")
        self.assertEqual(details[0]["line"], 12)
        gate = {"status": "fail", "compile_error_details": details,
                "compile_errors": [log.strip()]}
        runtime = {"status": "fail",
                   "runtime_errors": ["NullReferenceException: boom"]}
        text = gs.feedback(1, {"passed": 1, "total": 2,
                               "checks": {"a": True, "b": False}},
                           gate, None, runtime)
        self.assertIn("Assets/Scripts/Player.cs(12,34)", text)
        self.assertIn("CS1003", text)
        self.assertIn("Unity runtime smoke errors", text)
        self.assertIn("NullReferenceException", text)

    def test_screenshot_runner_writes_files_and_cleans_script(self):
        def fake_run(cmd, capture_output, text, timeout, env):
            d = Path(env["GAMESTUDIO_CAPTURE_DIR"])
            d.mkdir(parents=True, exist_ok=True)
            (d / "camera-01.png").write_bytes(b"png")
            return SimpleNamespace(returncode=0)
        with tempfile.TemporaryDirectory() as t:
            project = Path(t) / "project"
            out = Path(t) / "out"
            with mock.patch.object(gs.subprocess, "run", fake_run):
                res = gs.capture_screenshots(
                    project, out, 1, "/fake/unity")
            self.assertEqual(res["status"], "pass")
            self.assertEqual(res["files"],
                             ["screenshots/pass-01/camera-01.png"])
            self.assertFalse((project / "Assets/Editor"
                              / "GameStudioHarnessCapture.cs").exists())

    def test_runtime_smoke_gate_reports_errors_and_cleans_script(self):
        def fake_run(cmd, capture_output, text, timeout, env):
            Path(env["GAMESTUDIO_SMOKE_LOG"]).write_text(
                "NullReferenceException: boom\n---")
            return SimpleNamespace(returncode=0)
        with tempfile.TemporaryDirectory() as t:
            project = Path(t) / "project"
            with mock.patch.object(gs.subprocess, "run", fake_run):
                res = gs.runtime_smoke_gate(project, "/fake/unity")
            self.assertEqual(res["status"], "fail")
            self.assertIn("NullReferenceException",
                          res["runtime_errors"][0])
            self.assertFalse((project / "Assets/Editor"
                              / "GameStudioHarnessSmoke.cs").exists())


class TestPassLoop(unittest.TestCase):
    def test_two_passes_improve(self):
        replies = [json.dumps({"files": {"README.md": "short"}}),
                   json.dumps({"files": GOOD})]
        def fake_chat(*a):
            return replies.pop(0), {"total_tokens": 10}
        with tempfile.TemporaryDirectory() as t:
            args = SimpleNamespace(
                output=str(Path(t) / "out"), resume=False, passes=2,
                base_url="http://x/v1", model="m", label="m-gs",
                temperature=0.7, max_tokens=100, backend="mock",
                ctx="128k", kv="q4", harness="minimal",
                unity_path=None, unity_timeout=10)
            report = gs.run(args, chat_fn=fake_chat)
            self.assertEqual(report["final_passed"], report["total"])
            self.assertEqual(report["unity_gate"]["status"],
                             "not_integrated")
            self.assertIsNone(report["visual_judge"])
            self.assertEqual(len(report["history"]), 2)
            self.assertGreater(report["history"][1]["passed"],
                               report["history"][0]["passed"])

    def test_plateau_early_stop(self):
        t, report = run_replies([GOOD, GOOD, GOOD, GOOD])
        with t:
            self.assertEqual(report["stop_reason"],
                             "plateau_3_passes_no_gain")
            self.assertEqual(report["passes_used"], 4)
            self.assertEqual(report["best_pass"], 1)
            self.assertEqual(report["checkpoints"], [1, 4])

    def test_regression_early_stop_keeps_best(self):
        bad = {"README.md": "short"}
        # second reply overwrites good files with stubs -> checks drop
        wreck = {k: "using UnityEngine;\npublic class X { }\n"
                 for k in GOOD if k.endswith(".cs")}
        t, report = run_replies([GOOD, wreck, wreck])
        with t:
            self.assertEqual(report["stop_reason"], "regression_2_passes")
            self.assertEqual(report["passes_used"], 3)
            self.assertEqual(report["best_pass"], 1)
            self.assertLess(report["final_passed"], report["best_passed"])
            best = Path(t.name) / "out" / "best-project"
            self.assertTrue((best / "Assets/Scripts/Battle.cs").exists())
            self.assertIn("battleArena",
                          (best / "Assets/Scripts/Battle.cs").read_text())

    def test_improvement_no_early_stop(self):
        keys = list(GOOD)
        replies = []
        for n in (3, 6, 9, len(keys)):
            replies.append({k: GOOD[k] for k in keys[:n]})
        t, report = run_replies(replies, passes=4)
        with t:
            self.assertEqual(report["stop_reason"], "completed_budget")
            self.assertEqual(report["passes_used"], 4)
            self.assertEqual(report["best_pass"], 4)
            self.assertEqual(report["checkpoints"], [1, 4])

    def test_scifi_prompt_and_fixture_pass_same_checks(self):
        low = gs.PROMPTS["scifi"].lower()
        for w in ("district", "reactor", "slums", "neon", "credits",
                  "hotel", "orb", "boss", "defend", "flee"):
            self.assertIn(w, low)
        for w in ("materia", "midgar", "shinra", "mako", "final fantasy"):
            self.assertNotRegex(low, r"\b" + w + r"\b")
        # Same systems, sci-fi nouns: checker must accept both themes.
        swap = [("village", "district"), ("forest", "factory"),
                ("ruins", "reactor"), ("ruin", "reactor"),
                ("inn", "hotel"), ("gold", "credits")]
        scifi = {}
        for k, v in GOOD.items():
            for a, b in swap:
                v = v.replace(a, b).replace(a.title(), b.title())
            scifi[k] = v
        with tempfile.TemporaryDirectory() as t:
            proj = make_project(t, scifi)
            result = gs.run_checks(proj)
            self.assertEqual(result["passed"], result["total"],
                             [c for c, ok in result["checks"].items()
                              if not ok])

    def test_theme_recorded_in_report(self):
        t, report = run_replies([GOOD], passes=1)
        with t:
            self.assertEqual(report["theme"], "medieval")
            self.assertEqual(report["provenance"]["theme"], "medieval")



GOOD_FREE = {
 "Assets/Editor/SceneBuilder.cs": """
using UnityEditor; using UnityEngine;
public static class SceneBuilder {
  [MenuItem("Game/Build")] public static void Build() {
    var b = GameObject.CreatePrimitive(PrimitiveType.Cube);
    b.GetComponent<Renderer>().material = new Material(Shader.Find("Standard"));
  } }""",
 "Assets/Scripts/Game.cs": """
using UnityEngine;
public class Game : MonoBehaviour {
  public int score; public int level; public float speed;
  public void StartGame() { score = 0; }
  public void PauseGame() { }
  public void Restart() { StartGame(); }
  void Update() {
    if (Input.GetKeyDown(KeyCode.Space)) Spawn();
    if (Input.GetAxis("Horizontal") > 0) score++;
  }
  void Spawn() { }
  public void GameOver() { /* you lose, final score */ }
  public void Win() { /* you win, next level, difficulty rises, wave */ }
}""",
 "Assets/Scripts/Hud.cs": """
using UnityEngine;
public class Hud : MonoBehaviour {
  // canvas hud menu, settings volume quality, save load playerprefs
  void Update() { }
}""",
 "README.md": ("# Moon Orchard\n\nControls: arrow keys move, Space drop, "
   "P pause, R restart. Build: open in Unity, run Game > Build "
   "(SceneBuilder), press Play. Stack fruit, clear rows, score rises, "
   "levels get faster. Settings menu has volume. " * 2),
}
DECL = {"title": "Moon Orchard", "genre": "falling-block puzzler",
        "theme": "lunar orchard at night",
        "reason": "Stacking fruit under low gravity is readable, tense "
                  "and finishable in a small slice.",
        "tool_plan": "Unity primitives + procedural materials; Blender "
                     "Python script in tools/ for a hero tree; no GUI "
                     "tools, scripted assets only.",
        "plan": ["P1 core loop + controls", "P2 menus/HUD/polish"],
        "chosen_passes": 1}


class TestArchitectureDeclaration(unittest.TestCase):
    def test_parse_and_invalid(self):
        decl = {"systems": ["player", "battle"],
                "style_plan": ["warm palette"],
                "file_plan": ["Assets/Scripts/Player.cs - movement"],
                "milestones": ["P1-3 core loop"]}
        d = gs.parse_arch_declaration(json.dumps(decl))
        self.assertEqual(d, decl)
        for bad in ("no json", "{}",
                    json.dumps({"systems": [], "style_plan": ["x"],
                                "file_plan": ["x"], "milestones": ["x"]})):
            with self.assertRaises((ValueError, json.JSONDecodeError)):
                gs.parse_arch_declaration(bad)

    def _run_assigned(self, replies, passes=1, theme="medieval"):
        queue = list(replies)
        def fake_chat(*a):
            return queue.pop(0), {"total_tokens": 10}
        t = tempfile.TemporaryDirectory()
        args = SimpleNamespace(
            output=str(Path(t.name) / "out"), resume=False, passes=passes,
            base_url="http://x/v1", model="m", label="m-gs",
            theme=theme, temperature=0.7, max_tokens=100,
            backend="mock", ctx="128k", kv="q4", harness="minimal",
            unity_path=None, unity_timeout=10, arch_declaration=True)
        return t, gs.run(args, chat_fn=fake_chat)

    def test_arch_declaration_recorded_in_report(self):
        decl = {"systems": ["player", "battle"],
                "style_plan": ["warm palette"],
                "file_plan": ["Assets/Scripts/Player.cs - movement"],
                "milestones": ["P1-3 core loop"]}
        t, report = self._run_assigned(
            [json.dumps(decl), json.dumps({"files": GOOD})])
        with t:
            self.assertEqual(report["status"], "complete")
            self.assertEqual(report["declaration"], decl)
            self.assertEqual(
                report["plan_vs_actual"]["milestones_declared"],
                ["P1-3 core loop"])
            self.assertEqual(
                report["plan_vs_actual"]["systems_declared"],
                ["player", "battle"])
            self.assertTrue((Path(t.name) / "out"
                             / "arch-declaration-reply.txt").exists())

    def test_invalid_arch_declaration_is_invalid_run(self):
        t, report = self._run_assigned(["I refuse to choose."])
        with t:
            self.assertEqual(report["status"], "invalid")
            self.assertEqual(report["stop_reason"],
                             "invalid_architecture_declaration")
            self.assertIsNone(report["declaration"])
            self.assertIn("refuse", report["declaration_raw"])
            self.assertEqual(report["history"], [])


class TestFreeTrack(unittest.TestCase):
    def test_declaration_parse_and_invalid(self):
        d = gs.parse_declaration(json.dumps(DECL), ceiling=20)
        self.assertEqual(d["title"], DECL["title"])
        self.assertEqual(d["plan"], DECL["plan"])
        self.assertEqual(d["chosen_passes"], 1)
        self.assertFalse(d["passes_clamped"])
        for bad in ("no json", "{}", json.dumps({"title": "X"})):
            with self.assertRaises((ValueError, json.JSONDecodeError)):
                gs.parse_declaration(bad)

    def test_free_fixture_own_denominator(self):
        with tempfile.TemporaryDirectory() as t:
            r = gs.run_checks_free(make_project(t, GOOD_FREE), DECL)
            self.assertEqual([k for k, v in r["checks"].items() if not v],
                             [])
            self.assertEqual(r["total"], len(gs.FREE_CHECK_IDS))
            self.assertNotEqual(r["total"], 33)
            r2 = gs.run_checks_free(Path(t) / "project", None)
            self.assertFalse(r2["checks"]["declaration"])

    def test_free_prompt_genre_freedom_and_tools(self):
        low = gs.PROMPT_FREE.lower()
        for w in ("any genre", "does not have to be an rpg", "unity",
                  "blender", "krita", "gimp", "audacity", "vs code",
                  "git + lfs", "dotnet", "not available"):
            self.assertIn(w, low)
        for w in ("tetris", "skyrim", "pong"):
            self.assertNotRegex(low, r"\b" + w + r"\b")
        # assigned tracks also disclose tools, briefly
        self.assertIn("blender", gs.PROMPT.lower())
        self.assertIn("blender", gs.PROMPT_SCIFI.lower())

    def _run_free(self, replies, passes=1):
        queue = list(replies)
        def fake_chat(*a):
            return queue.pop(0), {"total_tokens": 10}
        t = tempfile.TemporaryDirectory()
        args = SimpleNamespace(
            output=str(Path(t.name) / "out"), resume=False, passes=passes,
            base_url="http://x/v1", model="m", label="m-gs-free",
            theme="free", temperature=0.7, max_tokens=100,
            backend="mock", ctx="128k", kv="q4", harness="minimal",
            unity_path=None, unity_timeout=10)
        return t, gs.run(args, chat_fn=fake_chat)

    def test_free_run_records_declaration(self):
        t, report = self._run_free(
            [json.dumps(DECL), json.dumps({"files": GOOD_FREE})])
        with t:
            self.assertEqual(report["track"], "free")
            self.assertEqual(report["declaration"]["title"],
                             DECL["title"])
            self.assertEqual(report["planned_passes"], 1)
            self.assertEqual(report["plan_vs_actual"]["milestones_declared"],
                             DECL["plan"])
            self.assertEqual(report["final_passed"], report["total"])
            self.assertEqual(report["total"], len(gs.FREE_CHECK_IDS))

    def test_free_invalid_declaration_is_invalid_run(self):
        t, report = self._run_free(["I refuse to choose."])
        with t:
            self.assertEqual(report["status"], "invalid")
            self.assertEqual(report["passes_used"], 0)
            self.assertEqual(report["history"], [])
            self.assertIsNone(report["declaration"])
            self.assertIn("refuse", report["declaration_raw"])

    def test_chosen_passes_clamped_to_ceiling(self):
        d = gs.parse_declaration(
            json.dumps(dict(DECL, chosen_passes=100)), ceiling=20)
        self.assertEqual(d["chosen_passes"], 20)
        self.assertEqual(d["chosen_passes_requested"], 100)
        self.assertTrue(d["passes_clamped"])
        with self.assertRaises(ValueError):
            gs.parse_declaration(json.dumps(dict(DECL, chosen_passes=0)))

    def test_model_declares_done_early(self):
        decl = dict(DECL, chosen_passes=20)
        t, report = self._run_free(
            [json.dumps(decl),
             json.dumps({"files": GOOD_FREE, "done": True,
                         "summary": "Moon Orchard complete"})], passes=20)
        with t:
            self.assertEqual(report["stop_reason"], "model_declared_done")
            self.assertEqual(report["passes_used"], 1)
            self.assertEqual(report["planned_passes"], 20)
            self.assertEqual(
                report["plan_vs_actual"]["done_summary"],
                "Moon Orchard complete")

class TestResume(unittest.TestCase):
    def _args(self, out, passes=20, theme="medieval", resume=True):
        return SimpleNamespace(
            output=str(out), resume=resume, passes=passes,
            base_url="http://x/v1", model="m", label="m-gs",
            theme=theme, temperature=0.7, max_tokens=100,
            backend="mock", ctx="128k", kv="q4", harness="minimal",
            unity_path=None, unity_timeout=10)

    def test_resume_continues_from_saved_passes(self):
        keys = list(GOOD)
        seq = [{k: GOOD[k] for k in keys[:3]},
               {k: GOOD[k] for k in keys[:6]}, GOOD, GOOD]
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "out"
            calls = {"n": 0}

            def crashing_chat(*a):
                calls["n"] += 1
                if calls["n"] == 3:
                    raise RuntimeError("simulated crash")
                return json.dumps({"files": seq[calls["n"] - 1]}), {}

            with self.assertRaises(RuntimeError):
                gs.run(self._args(out, passes=4, resume=False),
                       chat_fn=crashing_chat)
            before = json.loads((out / "pass-01.json").read_text())

            seen = []
            queue = [json.dumps({"files": seq[2]}),
                     json.dumps({"files": seq[3]})]

            def resume_chat(base, model, messages, temp, max_tokens):
                seen.append([m["content"] for m in messages])
                return queue.pop(0), {}

            report = gs.run(self._args(out, passes=4),
                            chat_fn=resume_chat)
            self.assertTrue(report["resumed"])
            self.assertEqual(report["resumed_from_pass"], 3)
            self.assertEqual([e["pass"] for e in report["history"]],
                             [1, 2, 3, 4])
            self.assertEqual(report["history"][0]["passed"],
                             before["passed"])
            self.assertEqual(report["passes_used"], 4)
            self.assertIn("Pass 2 automated checks", seen[0][-1])
            self.assertIn("Current project files:", seen[0][-1])

    def test_resume_free_reuses_declaration(self):
        decl = dict(DECL, chosen_passes=3)
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "out"
            queue = [json.dumps(decl),
                     json.dumps({"files": {"README.md": "short"}})]

            def crashing_chat(*a):
                if queue:
                    return queue.pop(0), {}
                raise RuntimeError("simulated crash")

            with self.assertRaises(RuntimeError):
                gs.run(self._args(out, passes=20, theme="free",
                                  resume=False),
                       chat_fn=crashing_chat)

            calls = []
            queue = [json.dumps({"files": GOOD_FREE}),
                     json.dumps({"files": GOOD_FREE})]

            def resume_chat(*a):
                calls.append(a)
                return queue.pop(0), {}

            report = gs.run(self._args(out, passes=20, theme="free"),
                            chat_fn=resume_chat)
            self.assertEqual(len(calls), 2)  # no new declaration call
            self.assertTrue(report["resumed"])
            self.assertEqual(report["resumed_from_pass"], 2)
            self.assertEqual(report["declaration"]["title"], "Moon Orchard")
            self.assertEqual(report["passes_used"], 3)
            self.assertEqual(report["planned_passes"], 3)
            self.assertEqual(report["final_passed"], report["total"])

    def test_resume_rejects_gap(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "out"
            (out / "project").mkdir(parents=True)
            (out / "pass-01.json").write_text('{"pass": 1}')
            (out / "pass-03.json").write_text('{"pass": 3}')
            with self.assertRaises(SystemExit):
                gs.run(self._args(out), chat_fn=lambda *a: ("{}", {}))

    def test_resume_already_stopped_does_not_continue(self):
        t, report = run_replies([GOOD, GOOD, GOOD, GOOD])
        with t:
            self.assertEqual(report["stop_reason"],
                             "plateau_3_passes_no_gain")

            def forbidden(*a):
                raise AssertionError("chat must not be called")

            out = Path(t.name) / "out"
            again = gs.run(self._args(out), chat_fn=forbidden)
            self.assertTrue(again["resumed"])
            self.assertEqual(again["passes_used"], 4)
            self.assertEqual(again["stop_reason"],
                             "plateau_3_passes_no_gain")
            self.assertEqual(len(again["history"]), 4)


class TestManifestRepair(unittest.TestCase):
    BAD = '{"files": {"Assets/Scripts/A.cs": "class A {'

    def _args(self):
        return SimpleNamespace(base_url="http://x/v1", model="m",
                               temperature=0.7, max_tokens=100)

    def test_file_cap_is_twelve_and_asks_for_split(self):
        files = {f"Assets/Scripts/S{i}.cs": "class S {}" for i in range(13)}
        with self.assertRaises(gs.ManifestTooManyFiles) as cm:
            gs.parse_manifest(json.dumps({"files": files}))
        msg = gs.repair_message("", cm.exception)
        self.assertIn("12 files", msg)
        self.assertIn("later passes", msg)

    def test_repair_prompt_names_position(self):
        try:
            gs.parse_manifest(self.BAD)
        except json.JSONDecodeError as exc:
            msg = gs.repair_message(self.BAD, exc)
        self.assertIn("could not be parsed", msg)
        self.assertIn("character", msg)
        self.assertIn(">>>", msg)

    def test_repair_retries_and_keeps_attempts(self):
        out = Path(tempfile.mkdtemp(prefix="gs-repair-"))
        try:
            good = json.dumps({"files": {"README.md": "ok"}})
            seen = []

            def fake_chat(base, model, messages, temp, max_tokens):
                seen.append(messages[-1]["content"])
                return good, {"total_tokens": 1}

            manifest, attempts = gs.parse_with_repairs(
                out, 1, self.BAD, {}, self._args(), fake_chat,
                [{"role": "user", "content": "seed"}])
            self.assertIsNotNone(manifest)
            self.assertEqual([a["ok"] for a in attempts], [False, True])
            self.assertIn("could not be parsed", seen[0])
            self.assertTrue((out / "pass-01-repair-1-prompt.txt").exists())
            self.assertTrue((out / "pass-01-repair-1-reply.txt").exists())
            self.assertTrue((out / "pass-01-repair-1-prompt.txt")
                            .read_text().startswith("Your reply"))
        finally:
            shutil.rmtree(out, ignore_errors=True)

    def test_repair_exhaustion_returns_none(self):
        out = Path(tempfile.mkdtemp(prefix="gs-repair-"))
        try:
            def fake_chat(*a):
                return self.BAD, {}

            manifest, attempts = gs.parse_with_repairs(
                out, 2, self.BAD, {}, self._args(), fake_chat,
                [{"role": "user", "content": "seed"}])
            self.assertIsNone(manifest)
            self.assertEqual(len(attempts), 3)
            self.assertEqual(gs.MAX_REPAIRS_PER_PASS, 2)
            self.assertTrue((out / "pass-02-repair-2-reply.txt").exists())
            self.assertFalse((out / "pass-02-repair-3-reply.txt").exists())
        finally:
            shutil.rmtree(out, ignore_errors=True)

    def test_truncated_reply_asks_for_smaller_manifest(self):
        out = Path(tempfile.mkdtemp(prefix="gs-repair-"))
        try:
            def fake_chat(*a):
                return json.dumps({"files": {"README.md": "ok"}}), {}

            manifest, attempts = gs.parse_with_repairs(
                out, 3, self.BAD, {"finish_reason": "length"},
                self._args(), fake_chat,
                [{"role": "user", "content": "seed"}])
            self.assertIsNotNone(manifest)
            self.assertTrue(attempts[0]["truncated"])
            self.assertEqual(attempts[0]["kind"], "truncated")
            prompt = (out / "pass-03-repair-1-prompt.txt").read_text()
            self.assertIn("output token limit", prompt)
            self.assertIn("2-3", prompt)
        finally:
            shutil.rmtree(out, ignore_errors=True)

    def test_repair_does_not_replay_the_large_bad_reply(self):
        out = Path(tempfile.mkdtemp(prefix="gs-repair-"))
        try:
            big = self.BAD + "x" * 60_000
            seen = []

            def fake_chat(base, model, messages, temp, max_tokens):
                seen.append([m["content"] for m in messages])
                return json.dumps({"files": {"README.md": "ok"}}), {}

            gs.parse_with_repairs(
                out, 1, big, {}, self._args(), fake_chat,
                [{"role": "user", "content": "seed"}])
            self.assertNotIn(big, seen[0])
            self.assertLess(sum(len(c) for c in seen[0]), len(big))
            self.assertIn("could not be parsed", seen[0][-1])
        finally:
            shutil.rmtree(out, ignore_errors=True)

    def test_salvage_keeps_complete_prefix(self):
        full = json.dumps({"files": {
            "Assets/Scripts/A.cs": "class A {}",
            "Assets/Scripts/B.cs": "class B {}"}})
        broken = full[:full.index("class B") + len("class B")]
        m = gs.salvage_manifest(broken)
        self.assertIsNotNone(m)
        self.assertEqual(list(m["files"]), ["Assets/Scripts/A.cs"])
        self.assertEqual(m["salvaged"]["files"], 1)

    def test_salvage_drops_entry_closed_by_inner_quote(self):
        text = ('{"files": {"Assets/Scripts/A.cs": "class A {}", '
                '"Assets/Scripts/B.cs": "class B " + x}}')
        m = gs.salvage_manifest(text)
        self.assertIsNotNone(m)
        self.assertEqual(list(m["files"]), ["Assets/Scripts/A.cs"])

    def test_salvage_nothing_usable(self):
        self.assertIsNone(gs.salvage_manifest('{"files": {"Assets/Scripts/A.cs": "cla'))
        self.assertIsNone(gs.salvage_manifest("no json here"))

    def test_parse_with_repairs_salvages_instead_of_retrying(self):
        out = Path(tempfile.mkdtemp(prefix="gs-repair-"))
        try:
            good = json.dumps({"files": {"Assets/Scripts/A.cs": "class A {}"}})
            broken = good[:-2] + ',"Assets/Scripts/B.cs": "class B'

            def fake_chat(*a):
                self.fail("repair should not run when files are salvageable")

            manifest, attempts = gs.parse_with_repairs(
                out, 4, broken, {}, self._args(), fake_chat,
                [{"role": "user", "content": "seed"}])
            self.assertIsNotNone(manifest)
            self.assertTrue(attempts[0]["salvaged"])
            self.assertEqual(attempts[0]["recovered_files"], 1)
            self.assertFalse((out / "pass-04-repair-1-prompt.txt").exists())
        finally:
            shutil.rmtree(out, ignore_errors=True)

    def test_run_records_salvage_and_continues(self):
        out = Path(tempfile.mkdtemp(prefix="gs-repair-run-"))
        try:
            good = json.dumps({"files": {"README.md": "# game\n"}})
            broken = good[:-2] + ',"Assets/Scripts/B.cs": "class B'

            def fake_chat(*a):
                return broken, {}

            args = SimpleNamespace(
                output=str(out), resume=False, passes=1,
                base_url="http://x/v1", model="m", label="m-gs",
                temperature=0.7, max_tokens=100, backend="mock",
                ctx="128k", kv="q4", harness="minimal",
                unity_path=None, unity_timeout=10)
            report = gs.run(args, chat_fn=fake_chat)
            self.assertEqual(report["status"], "complete")
            self.assertEqual(report["salvage_count"], 1)
            self.assertEqual(report["history"][0]["salvaged"]["files"], 1)
            self.assertTrue((out / "project" / "README.md").exists())
        finally:
            shutil.rmtree(out, ignore_errors=True)

    def test_run_repairs_then_completes(self):
        out = Path(tempfile.mkdtemp(prefix="gs-repair-run-"))
        try:
            replies = [self.BAD, json.dumps({"files": GOOD})]

            def fake_chat(*a):
                return replies.pop(0), {"total_tokens": 1}

            args = SimpleNamespace(
                output=str(out), resume=False, passes=1,
                base_url="http://x/v1", model="m", label="m-gs",
                temperature=0.7, max_tokens=100, backend="mock",
                ctx="128k", kv="q4", harness="minimal",
                unity_path=None, unity_timeout=10)
            report = gs.run(args, chat_fn=fake_chat)
            self.assertEqual(report["status"], "complete")
            self.assertEqual(report["history"][0]["repairs"][0]["ok"], False)
            self.assertEqual(report["history"][0]["repairs"][1]["ok"], True)
            self.assertEqual(report["repair_count"], 1)
            self.assertEqual(report["final_passed"], report["total"])
        finally:
            shutil.rmtree(out, ignore_errors=True)

    def test_run_stops_cleanly_when_repairs_exhausted(self):
        out = Path(tempfile.mkdtemp(prefix="gs-repair-run-"))
        try:
            def fake_chat(*a):
                return self.BAD, {}

            args = SimpleNamespace(
                output=str(out), resume=False, passes=2,
                base_url="http://x/v1", model="m", label="m-gs",
                temperature=0.7, max_tokens=100, backend="mock",
                ctx="128k", kv="q4", harness="minimal",
                unity_path=None, unity_timeout=10)
            report = gs.run(args, chat_fn=fake_chat)
            self.assertEqual(report["status"], "parse_failed")
            self.assertEqual(report["stop_reason"], "parse_failed")
            self.assertEqual(report["history"], [])
            self.assertEqual(report["passes_used"], 0)
            self.assertIsNone(report["publish"])
            self.assertEqual(report["parse_failure"]["pass"], 1)
            self.assertEqual(len(report["parse_failure"]["repairs"]), 3)
            self.assertTrue((out / "checks.json").exists())
        finally:
            shutil.rmtree(out, ignore_errors=True)


class TestPublishBest(unittest.TestCase):
    def _report(self):
        return {"suite": gs.SUITE, "version": gs.VERSION, "label": "m-gs",
                "model": "Qwen4/Sc117", "theme": "scifi", "best_pass": 3,
                "best_passed": 30, "total": 33,
                "stop_reason": "completed_budget",
                "best_checks": {"project_structure": True},
                "provenance": {"backend": "mock"}}

    def test_publishes_best_snapshot_only_and_never_merges(self):
        out = Path(tempfile.mkdtemp(prefix="gs-pub-"))
        try:
            best = out / "best-project"
            (best / "Assets" / "Scripts").mkdir(parents=True)
            (best / "Assets" / "Scripts" / "Game.cs").write_text("class G {}\n")
            (best / "README.md").write_text("# game\n")
            git_calls, gh_calls, seen = [], [], {}

            def fake_git(args, cwd, timeout=120):
                git_calls.append(list(args))
                if args[:1] == ["symbolic-ref"]:
                    return SimpleNamespace(returncode=0, stdout="main\n",
                                           stderr="")
                if args[:1] == ["add"]:
                    root = Path(cwd)
                    seen["files"] = sorted(
                        str(p.relative_to(root)) for p in root.rglob("*")
                        if p.is_file())
                return SimpleNamespace(returncode=0, stdout="", stderr="")

            def fake_gh(args, timeout=120):
                gh_calls.append(list(args))
                if args[:2] == ["pr", "view"]:
                    return SimpleNamespace(
                        returncode=0, stderr="", stdout=json.dumps({
                            "number": 7, "url": "https://x/pull/7",
                            "state": "OPEN", "baseRefName": "main",
                            "headRefName": "lab/x", "mergedAt": None}))
                return SimpleNamespace(returncode=0, stderr="",
                                       stdout="https://x/pull/7\n")

            def fake_run(argv, **kw):
                clone = Path(argv[5])
                clone.mkdir(parents=True, exist_ok=True)
                return SimpleNamespace(returncode=0, stdout="", stderr="")

            with mock.patch.object(gs, "_git", fake_git), \
                 mock.patch.object(gs, "_gh", fake_gh), \
                 mock.patch.object(gs, "gh_auth_ok", return_value=True), \
                 mock.patch.object(gs.subprocess, "run", fake_run):
                res = gs.publish_best(out, self._report())
            self.assertTrue(res["ok"], res)
            self.assertTrue(res["branch"].startswith("lab/gamestudio-"))
            self.assertRegex(res["dest"],
                             r"^gamestudio/\d{8}-qwen4-sc117-scifi$")
            self.assertTrue(any(f.startswith("gamestudio/")
                                and f.endswith("run.json")
                                for f in seen["files"]))
            self.assertTrue(any(f.startswith("gamestudio/")
                                and f.endswith("Assets/Scripts/Game.cs")
                                for f in seen["files"]))
            self.assertTrue(any(c[:3] == ["pr", "create", "--repo"]
                                for c in gh_calls))
            body = next(c[c.index("--body") + 1] for c in gh_calls
                        if c[:2] == ["pr", "create"])
            self.assertIn("## What AI built", body)
            self.assertIn("## Result", body)
            self.assertIn("## Review", body)
            self.assertIn("Best pass 3: 30/33", body)
            flat = ([x for c in git_calls for x in c]
                    + [x for c in gh_calls for x in c])
            self.assertFalse(any(x == "merge" for x in flat))
            self.assertEqual(git_calls[0][:3], ["symbolic-ref", "--short",
                                                "HEAD"])
        finally:
            shutil.rmtree(out, ignore_errors=True)

    def test_root_readme_gets_gamestudio_entry(self):
        out = Path(tempfile.mkdtemp(prefix="gs-pub-"))
        try:
            best = out / "best-project"
            best.mkdir()
            (best / "README.md").write_text(
                "# SLAGFALL :: Ashglass Foundry\n\nA sci-fi JRPG slice.\n")
            clone = out / "rnd_lab"
            clone.mkdir()
            (clone / "README.md").write_text(
                "# rnd_lab\n\n- [old](creations/old/) — old run\n")
            report = self._report()
            report["best_passed"] = 31
            report["best_checks"] = {"project_structure": True,
                                     "party_status": False}
            dest = "gamestudio/20261212-qwen4-scifi"
            self.assertTrue(gs._update_root_readme(clone, dest, report, best))
            text = (clone / "README.md").read_text()
            self.assertIn("## GameStudio", text)
            self.assertIn(
                "- [2026-12-12 Qwen4/Sc117 scifi]"
                "(gamestudio/20261212-qwen4-scifi/) — "
                "SLAGFALL :: Ashglass Foundry (31/33)", text)
            self.assertFalse(gs._update_root_readme(clone, dest, report, best))
            self.assertEqual(text.count(f"]({dest}/)"), 1)
        finally:
            shutil.rmtree(out, ignore_errors=True)

    def test_seed_readme_uses_declaration_title(self):
        out = Path(tempfile.mkdtemp(prefix="gs-pub-"))
        try:
            best = out / "best-project"
            best.mkdir()
            (best / "README.md").write_text(
                "# Seeded project\n\nThe model replaces this README.\n")
            report = self._report()
            report["declaration"] = {"title": "Neon Drift",
                                     "genre": "twin-stick arena roguelite"}
            self.assertEqual(gs._game_title(best, report), "Neon Drift")
            self.assertIn("Neon Drift — twin-stick", gs._game_blurb(best, report))
        finally:
            shutil.rmtree(out, ignore_errors=True)

    def test_no_best_project_is_an_error(self):
        out = Path(tempfile.mkdtemp(prefix="gs-pub-"))
        try:
            res = gs.publish_best(out, self._report())
            self.assertFalse(res["ok"])
            self.assertIn("best-project", res["error"])
        finally:
            shutil.rmtree(out, ignore_errors=True)

    def test_run_publishes_only_when_asked(self):
        def fake_chat(*a):
            return json.dumps({"files": GOOD, "done": True}), {}

        def make(publish):
            t = tempfile.mkdtemp(prefix="gs-pubrun-")
            args = SimpleNamespace(
                output=t, resume=False, passes=1,
                base_url="http://x/v1", model="m", label="m-gs",
                temperature=0.7, max_tokens=100, backend="mock",
                ctx="128k", kv="q4", harness="minimal",
                unity_path=None, unity_timeout=10, publish=publish)
            return t, args

        with mock.patch.object(gs, "publish_best",
                               return_value={"ok": True, "branch": "b",
                                             "pr": {"url": "u"},
                                             "error": None, "dest": "d"}) \
                as pub:
            t, args = make(True)
            try:
                report = gs.run(args, chat_fn=fake_chat)
                self.assertTrue(pub.called)
                self.assertEqual(report["publish"]["branch"], "b")
            finally:
                shutil.rmtree(t, ignore_errors=True)
            pub.reset_mock()
            t, args = make(False)
            try:
                report = gs.run(args, chat_fn=fake_chat)
                self.assertFalse(pub.called)
                self.assertNotIn("publish", report)
            finally:
                shutil.rmtree(t, ignore_errors=True)


class TestCompileScreen(unittest.TestCase):
    def test_undefined_types_fail_syntax_and_named_in_feedback(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "Assets/Scripts").mkdir(parents=True)
            (p / "Packages").mkdir(); (p / "ProjectSettings").mkdir()
            (p / "Packages/manifest.json").write_text('{"dependencies":{}}')
            (p / "Assets/Scripts/Game.cs").write_text(
                "using UnityEngine; public class Game : MonoBehaviour {"
                " void Update(){ var e = new Enemy();"
                " Projectile.Spawn(); } }")
            result = gs.run_checks_free(p, {"title":"t","genre":"g",
                "theme":"x","reason":"r","tool_plan":"u"})
            self.assertFalse(result["checks"]["csharp_syntax_sanity"])
            self.assertEqual(result["compile_screen"]["undefined_types"],
                             ["Enemy", "Projectile"])
            fb = gs.feedback(1, result, {"status": "not_integrated"}, None)
            self.assertIn("Enemy", fb); self.assertIn("Projectile", fb)

    def test_keycode_and_manifest_module_screen(self):
        from compile_screen import compile_screen
        bad = {"a.cs": "class A { void M(){"
               " if (Input.GetKeyDown(KeyCode.Enter)) {}"
               " if (Input.GetKeyDown(KeyCode.BackSpace)) {}"
               " JsonUtility.ToJson(this); } }"}
        f = compile_screen(bad, '{"dependencies":{}}')
        self.assertEqual(f["invalid_keycode_members"],
                         ["KeyCode.BackSpace (use KeyCode.Backspace)",
                          "KeyCode.Enter (use KeyCode.Return)"])
        self.assertEqual(f["missing_manifest_modules"],
                         ["com.unity.modules.jsonserialize"])
        good = {"a.cs": "class A { void M(){"
                " if (Input.GetKeyDown(KeyCode.Return)) {}"
                " JsonUtility.ToJson(this); } }"}
        f = compile_screen(good, '{"dependencies":'
                           '{"com.unity.modules.jsonserialize":"1.0.0"}}')
        self.assertFalse(any(f.values()))


if __name__ == "__main__":
    unittest.main()
