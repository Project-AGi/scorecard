using System.Collections.Generic;
using UnityEngine;

namespace Emberline
{
    public class QuestDirector : MonoBehaviour
    {
        public int PumpsCount;
        public bool PumpsDone;
        public bool BossStarted;
        public bool WinShown;

        public void Reset()
        {
            PumpsCount = 0;
            PumpsDone = false;
            BossStarted = false;
            WinShown = false;
        }

        public void OnPump()
        {
            PumpsCount++;
            PumpsDone = PumpsCount >= 2;
            ProcAudio.Confirm();
            if (Ui.I != null) Ui.I.Say("Coolant pump " + PumpsCount + " restarted.");
        }

        public static QuestDirector Find()
        {
            QuestDirector q = FindObjectOfType<QuestDirector>();
            return q;
        }

        void Update()
        {
            Game g = G.I;
            if (g == null) return;
            PlayerController pc = FindObjectOfType<PlayerController>();
            if (pc == null) return;

            if (g.Quest == QuestStage.Accepted && !PumpsDone)
            {
                if (pc.transform.position.z > 26f && pc.transform.position.z < 34f)
                {
                    g.Quest = QuestStage.Pumps;
                    if (Ui.I != null) Ui.I.Say("Objective updated: restart both coolant pumps in the Sump.");
                }
            }

            if (g.Quest == QuestStage.Pumps && PumpsCount >= 2)
            {
                g.Quest = QuestStage.Reactor;
                ProcAudio.Confirm();
                if (Ui.I != null) Ui.I.Say("Coolant is flowing. Return to SELA VURN inside Kiln Nine.");
            }

            if (g.Quest == QuestStage.Reactor && !BossStarted)
            {
                if (Vector3.Distance(pc.transform.position, Npcs.ById("sela").Pos) < 4f)
                {
                    BossStarted = true;
                    g.Quest = QuestStage.Boss;
                    BattleScene bs = FindObjectOfType<BattleScene>();
                    if (bs != null)
                    {
                        List<string> ids = new List<string>();
                        ids.Add("warden");
                        bs.StartBattle(ids, pc.transform.position, true);
                    }
                }
            }

            if (g.Quest == QuestStage.Complete && !WinShown)
            {
                WinShown = true;
                Menu m = FindObjectOfType<Menu>();
                if (m != null)
                {
                    m.Open = Menu.PanelType.Win;
                    Mode.Locked = true;
                }
                if (Ui.I != null) Ui.I.Say("QUEST COMPLETE: Kiln Nine is stable.");
            }
        }

        public static void OnVictory(List<Combatant> foes)
        {
            Game g = G.I;
            if (g == null) return;
            bool boss = false;
            foreach (Combatant c in foes)
                if (c.Def != null && c.Def.Boss) boss = true;
            if (!boss || g.Quest != QuestStage.Boss) return;

            g.Quest = QuestStage.Complete;
            g.Add("core_arc", 1);
            g.Add("tonic", 2);
            g.Credits += 300;
            if (Ui.I != null) Ui.I.Say("The WARDEN is down. Report to FOREMAN KAIN.");
        }
    }
}
