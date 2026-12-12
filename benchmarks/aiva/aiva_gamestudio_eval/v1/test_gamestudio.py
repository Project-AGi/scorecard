import json, shutil, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace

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
}""",
 "Assets/Scripts/SaveSystem.cs": """
using UnityEngine;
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


if __name__ == "__main__":
    unittest.main()
