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
  public float health = 30;
  void Update() { Chase(); } void Chase() { /* aggro patrol navmesh */ }
  public void TakeDamage(float d) { health -= d; }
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
   "Explore the village, forest and ruins, accept the quest, fight, "
   "collect the pickup, save and load from the pause menu.\n" * 2),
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

    def test_unity_gate_not_integrated(self):
        g = gs.unity_gate(Path("/tmp"), None)
        self.assertEqual(g["status"], "not_integrated")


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


if __name__ == "__main__":
    unittest.main()
