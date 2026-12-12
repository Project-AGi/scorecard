using System.Collections.Generic;
using UnityEngine;

namespace Slagfall {
  public class Quest {
    public QuestStage Stage = QuestStage.NotStarted;
    public int CoresCollected;
    public bool BossDown;
    public bool SentinelDown;
    public bool BossPending;
    public string Objective;

    public void Init() {
      Stage = QuestStage.NotStarted;
      CoresCollected = 0;
      BossDown = false;
      SentinelDown = false;
      BossPending = false;
      Objective = "Explore the Kettle Ward";
    }

    public void StartQuest() {
      if (Stage != QuestStage.NotStarted) return;
      Stage = QuestStage.CoresNeeded;
      UpdateObjective();
      if (Game.Instance != null) Sfx.Play("blip");
    }

    public void AddCore() {
      if (Stage != QuestStage.CoresNeeded) return;
      CoresCollected++;
      if (CoresCollected >= 3) {
        Stage = QuestStage.CoresLoaded;
        Objective = "Install the cores at the Vharn Reactor Console";
      } else {
        Objective = "Collect Ignition Cores (" + CoresCollected + "/3)";
      }
      if (Game.Instance != null && Game.Instance.Hud != null) Game.Instance.Hud.ObjectiveFlash = 2.5f;
    }

    public void LoadCores() {
      if (Stage == QuestStage.CoresNeeded && CoresCollected >= 3) {
        Stage = QuestStage.CoresLoaded;
        UpdateObjective();
      }
    }

    public void OnBossDefeated() {
      if (Stage == QuestStage.CoresLoaded && !BossDown) {
        BossDown = true;
        BossPending = false;
        Stage = QuestStage.Sentinel;
        Objective = "The Ashglass Sentinel wakes. Put it down.";
        if (Game.Instance != null && Game.Instance.Hud != null) Game.Instance.Hud.ObjectiveFlash = 3f;
        Sfx.Play("win");
      } else if (Stage == QuestStage.Sentinel && !SentinelDown) {
        SentinelDown = true;
        Stage = QuestStage.Complete;
        Objective = "The ward is warm. Contract complete.";
        if (Game.Instance != null) {
          Game.Instance.Inv.Credits += 500;
          Game.Instance.Party.GiveXp(200);
          Game.Instance.Inv.Add("o_sentinel", 1);
          Game.Instance.DeclareWin();
        }
        Sfx.Play("win");
      }
    }

    public void Evaluate() {
      if (Game.Instance == null) return;
      if (Stage == QuestStage.CoresNeeded) CoresCollected = Game.Instance.Inv.Count("q_core");
      if (Stage == QuestStage.CoresNeeded && CoresCollected >= 3) Stage = QuestStage.CoresLoaded;
      UpdateObjective();
    }

    public void Load(SaveState s) {
      Stage = s.quest;
      CoresCollected = s.cores;
      BossDown = s.bossDown;
      SentinelDown = s.sentinelDown;
      BossPending = (Stage == QuestStage.CoresLoaded);
      UpdateObjective();
    }

    public void UpdateObjective() {
      switch (Stage) {
        case QuestStage.NotStarted: Objective = "Speak with Overseer Dask in the Kettle Ward"; break;
        case QuestStage.CoresNeeded: Objective = "Collect Ignition Cores (" + CoresCollected + "/3) in the Slagmarch"; break;
        case QuestStage.CoresLoaded: Objective = "Install the cores at the Vharn Reactor Console"; break;
        case QuestStage.Sentinel: Objective = "Defeat the Ashglass Sentinel in the reactor core"; break;
        case QuestStage.BossDown: Objective = "The Sentinel stirs"; break;
        case QuestStage.Complete: Objective = "Contract complete \u2014 the ward is warm"; break;
      }
    }
  }

  public class ReactorConsole : MonoBehaviour {
    public void Use() {
      if (Game.Instance == null) return;
      var q = Game.Instance.Quest;
      if (q.Stage == QuestStage.NotStarted) {
        Dialog.Show("Reactor Console", "Cold. The ignition bank has no cores. Overseer Dask keeps the ward ledger.");
      } else if (q.Stage == QuestStage.CoresNeeded) {
        Dialog.Show("Reactor Console", "Ignition bank needs three cores. Slagmarch scavengers hoard them in the shanties.");
      } else if (q.Stage == QuestStage.CoresLoaded) {
        q.LoadCores();
        Dialog.Show("Reactor Console", "Three cores seated. Ignition sequence armed \u2014 but Foreman-Kell Grisk holds the core chamber.");
        Game.Instance.StartBossBattle();
      } else if (q.Stage == QuestStage.Sentinel) {
        Dialog.Show("Reactor Console", "The chamber is open. The Ashglass Sentinel is awake and lit.");
        Game.Instance.StartBossBattle();
      } else if (q.Stage == QuestStage.Complete) {
        Dialog.Show("Reactor Console", "The reactor hums steady. The ward is warm.");
      } else {
        Dialog.Show("Reactor Console", "The ignition bank is primed.");
      }
    }
  }

  public class BossTrigger : MonoBehaviour {
    public string enemyId = "kell";
    public bool once = true;
    public float radius = 5f;
    private bool _used;

    void OnTriggerEnter(Collider other) {
      if (other.GetComponent<PlayerController>() == null) return;
      if (Game.Instance == null) return;
      if (Game.Instance.State != Game.ExploreState) return;
      if (once && _used) return;
      var q = Game.Instance.Quest;
      if (enemyId == "kell" && q.Stage != QuestStage.CoresLoaded) return;
      if (enemyId == "sentinel" && q.Stage != QuestStage.Sentinel) return;
      _used = true;
      Game.Instance.StartBossBattle(enemyId);
    }

    void OnDrawGizmos() {
      Gizmos.color = new Color(1f, 0.4f, 0.15f, 0.5f);
      Gizmos.DrawWireSphere(transform.position, radius);
    }
  }
}
