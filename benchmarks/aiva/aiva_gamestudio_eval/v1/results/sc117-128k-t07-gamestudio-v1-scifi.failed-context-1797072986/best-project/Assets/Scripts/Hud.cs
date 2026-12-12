using UnityEngine;

namespace Emberline
{
    public class Hud : MonoBehaviour
    {
        public Ui ui;

        void Start()
        {
            ui = FindObjectOfType<Ui>();
        }

        void OnGUI()
        {
            if (ui == null || ui.T == null) return;
            Game g = G.I;
            if (g == null) return;

            if (Mode.Scene == "battle")
            {
                DrawBattleHud(g);
                return;
            }

            float y = 12f;
            for (int i = 0; i < g.Party.Count; i++)
            {
                PartyMember m = g.Party[i];
                Rect r = new Rect(12f, y, 250f, 46f);
                ui.DrawFrame(r, DB.HeroColor[i]);
                ui.Text(new Rect(r.x + 8f, r.y + 3f, r.width - 16f, 16f), DB.HeroNames[i] + "  LV" + m.Level, ui.T.SmallS, DB.HeroColor[i]);
                ui.Bar(new Rect(r.x + 8f, r.y + 21f, r.width - 60f, 6f), (float)m.Hp / m.MaxHp, ui.T.Good, new Color(0f, 0f, 0f, 0.7f));
                ui.Bar(new Rect(r.x + 8f, r.y + 30f, r.width - 60f, 5f), (float)m.Mp / Mathf.Max(1, m.MaxMp), ui.T.Neon, new Color(0f, 0f, 0f, 0.7f));
                ui.Text(new Rect(r.x + r.width - 50f, r.y + 20f, 44f, 14f), m.Hp + "/" + m.MaxHp, ui.T.SmallS, ui.T.Ink);
                ui.Text(new Rect(r.x + r.width - 50f, r.y + 31f, 44f, 14f), m.Mp + "/" + m.MaxMp, ui.T.SmallS, ui.T.Ink);
                y += 52f;
            }

            Rect quest = new Rect(12f, y + 6f, 340f, 56f);
            ui.DrawFrame(quest, ui.T.Warn);
            ui.Text(new Rect(quest.x + 8f, quest.y + 5f, quest.width - 16f, 16f), "CONTRACT", ui.T.HeadS, ui.T.Warn);
            ui.Text(new Rect(quest.x + 8f, quest.y + 24f, quest.width - 16f, 26f), g.Objective(), ui.T.SmallS, ui.T.Ink);

            Rect credits = new Rect(Screen.width - 190f, 12f, 178f, 34f);
            ui.DrawFrame(credits, ui.T.Good);
            ui.Text(new Rect(credits.x + 8f, credits.y + 8f, credits.width - 16f, 18f), g.Credits + " CREDITS", ui.T.Label, ui.T.Good);

            Rect hint = new Rect(Screen.width * 0.5f - 210f, Screen.height - 40f, 420f, 26f);
            ui.DrawFrame(hint, new Color(0.3f, 0.35f, 0.4f));
            ui.Text(new Rect(hint.x + 8f, hint.y + 5f, hint.width - 16f, 18f), "E INTERACT   M MENU   ESC PAUSE", ui.T.SmallS, new Color(0.7f, 0.78f, 0.85f));
        }

        void DrawBattleHud(Game g)
        {
            BattleScene bs = FindObjectOfType<BattleScene>();
            if (bs == null) return;

            Rect turn = new Rect(Screen.width * 0.5f - 160f, 10f, 320f, 30f);
            ui.DrawFrame(turn, ui.T.Neon);
            string who = bs.Actor != null ? (bs.Actor.Enemy ? "ENEMY TURN: " + bs.Actor.Name : "YOUR TURN: " + bs.Actor.Name) : "ENGAGEMENT";
            ui.Text(new Rect(turn.x + 8f, turn.y + 6f, turn.width - 16f, 18f), who, ui.T.Label, ui.T.Neon);

            float y = 60f;
            foreach (Combatant c in bs.Foes)
            {
                Rect r = new Rect(Screen.width - 300f, y, 288f, 40f);
                ui.DrawFrame(r, c.Def != null ? c.Def.Glow : ui.T.Bad);
                ui.Text(new Rect(r.x + 6f, r.y + 3f, r.width - 12f, 16f), c.Name + "  " + c.Hp + "/" + c.MaxHp, ui.T.SmallS, c.Alive ? ui.T.Ink : ui.T.Bad);
                ui.Bar(new Rect(r.x + 6f, r.y + 22f, r.width - 12f, 7f), (float)c.Hp / Mathf.Max(1, c.MaxHp), ui.T.Bad, new Color(0f, 0f, 0f, 0.7f));
                ui.Bar(new Rect(r.x + 6f, r.y + 31f, (r.width - 12f) * Mathf.Clamp01(c.Gauge), 5f), ui.T.Warn, new Color(0f, 0f, 0f, 0.7f));
                y += 46f;
            }

            float py = Screen.height - 260f;
            foreach (Combatant c in bs.Allies)
            {
                Rect r = new Rect(12f, py, 240f, 44f);
                ui.DrawFrame(r, DB.HeroColor[Mathf.Clamp(c.Index, 0, 2)]);
                ui.Text(new Rect(r.x + 6f, r.y + 3f, r.width - 12f, 16f), c.Name + "  " + c.Hp + "/" + c.MaxHp, ui.T.SmallS, c.Alive ? ui.T.Ink : ui.T.Bad);
                ui.Bar(new Rect(r.x + 6f, r.y + 21f, r.width - 12f, 7f), (float)c.Hp / Mathf.Max(1, c.MaxHp), ui.T.Good, new Color(0f, 0f, 0f, 0.7f));
                ui.Bar(new Rect(r.x + 6f, r.y + 30f, r.width - 12f, 6f), (float)c.Mp / Mathf.Max(1, c.MaxMp), ui.T.Neon, new Color(0f, 0f, 0f, 0.7f));
                ui.Bar(new Rect(r.x + 6f, r.y + 38f, (r.width - 12f) * Mathf.Clamp01(c.Gauge), 4f), ui.T.Warn, new Color(0f, 0f, 0f, 0.7f));
                py -= 50f;
            }

            if (bs.Log != null && bs.Log.Length > 0)
            {
                Rect log = new Rect(Screen.width * 0.5f - 260f, Screen.height - 96f, 520f, 40f);
                ui.DrawFrame(log, ui.T.Neon);
                ui.Text(new Rect(log.x + 10f, log.y + 10f, log.width - 20f, 24f), bs.Log, ui.T.BodyS, ui.T.Ink);
            }

            if (bs.Transitioning)
            {
                GUI.color = new Color(0f, 0f, 0f, Mathf.Clamp01(1f - bs.Transition));
                GUI.DrawTexture(new Rect(0f, 0f, Screen.width, Screen.height), Texture2D.whiteTexture);
                GUI.color = Color.white;
            }

            if (bs.Won || bs.Lost)
            {
                Rect end = new Rect(Screen.width * 0.5f - 220f, Screen.height * 0.5f - 90f, 440f, 180f);
                ui.Panel(end, bs.Won ? "VICTORY" : "DEFEAT", bs.Won ? ui.T.Good : ui.T.Bad);
                if (bs.Won)
                {
                    ui.Text(new Rect(end.x + 16f, end.y + 44f, end.width - 32f, 22f), "+" + bs.RewardXp + " XP    +" + bs.RewardCredits + " CREDITS", ui.T.BodyS, ui.T.Good);
                    ui.Text(new Rect(end.x + 16f, end.y + 70f, end.width - 32f, 22f), bs.Leveled ? "LEVEL UP! Stats increased." : "Experience banked.", ui.T.BodyS, ui.T.Ink);
                }
                else
                {
                    ui.Text(new Rect(end.x + 16f, end.y + 44f, end.width - 32f, 40f), "The party is carried back to the rest pod.", ui.T.BodyS, ui.T.Ink);
                }
                if (ui.Button(new Rect(end.x + 16f, end.y + end.height - 44f, end.width - 32f, 32f), "CONTINUE", true))
                {
                    bs.ReturnToWorld();
                }
            }
        }
    }
}
