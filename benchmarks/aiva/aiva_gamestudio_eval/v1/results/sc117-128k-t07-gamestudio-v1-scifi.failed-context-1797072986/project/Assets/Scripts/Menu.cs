using UnityEngine;

namespace Emberline
{
    public class Menu : MonoBehaviour
    {
        public enum PanelType { None, Pause, Status, Shop, Inn, Dialogue, Win }

        public PanelType Open = PanelType.None;
        public PartyStatus Status;
        public string Speaker;
        public string SpeakerColor = "#ffb347";
        public string[] Lines;
        public int LineIndex;
        public System.Action OnFinish;

        void Start()
        {
            Status = new PartyStatus();
        }

        public void ShowDialogue(string speaker, string color, params string[] lines)
        {
            Speaker = speaker;
            SpeakerColor = color;
            Lines = lines;
            LineIndex = 0;
            Open = PanelType.Dialogue;
            Mode.Locked = true;
            ProcAudio.Blip();
        }

        public void Advance()
        {
            if (Lines == null || Lines.Length == 0) { Close(); return; }
            if (LineIndex < Lines.Length - 1)
            {
                LineIndex++;
                ProcAudio.Blip();
                return;
            }
            ProcAudio.Back();
            System.Action done = OnFinish;
            OnFinish = null;
            Close();
            if (done != null) done();
        }

        public void Close()
        {
            Open = PanelType.None;
            Mode.Locked = false;
        }

        void Update()
        {
            if (Input.GetKeyDown(KeyCode.Escape))
            {
                if (Open != PanelType.None) Close();
                else { Open = PanelType.Pause; Mode.Locked = true; ProcAudio.Blip(); }
            }
            if (Input.GetKeyDown(KeyCode.M) && Mode.Scene == "world")
            {
                if (Open == PanelType.Status) Close();
                else if (Open == PanelType.None) { Open = PanelType.Status; Mode.Locked = true; ProcAudio.Blip(); }
            }
            if (Open == PanelType.Dialogue && (Input.GetKeyDown(KeyCode.E) || Input.GetKeyDown(KeyCode.Space) || Input.GetKeyDown(KeyCode.Return)))
            {
                Advance();
            }
        }

        void OnGUI()
        {
            Ui u = Ui.I;
            if (u == null || u.T == null) return;
            Game g = G.I;
            if (g == null) return;

            if (Open == PanelType.Dialogue) DrawDialogue(u, g);
            else if (Open == PanelType.Status) Status.Draw(g, u);
            else if (Open == PanelType.Pause) DrawPause(u, g);
            else if (Open == PanelType.Shop) DrawShop(u, g);
            else if (Open == PanelType.Inn) DrawInn(u, g);
            else if (Open == PanelType.Win) DrawWin(u, g);
        }

        void DrawDialogue(Ui u, Game g)
        {
            Rect box = new Rect(Screen.width * 0.5f - 340f, Screen.height - 190f, 680f, 160f);
            u.Panel(box, Speaker, u.T.Warn);
            Color c;
            if (!ColorUtility.TryParseHtmlString(SpeakerColor, out c)) c = u.T.Warn;
            GUI.color = c;
            GUI.DrawTexture(new Rect(box.x + 12f, box.y + 34f, 4f, box.height - 46f), Texture2D.whiteTexture);
            GUI.color = Color.white;
            string text = (Lines != null && LineIndex < Lines.Length) ? Lines[LineIndex] : string.Empty;
            u.Text(new Rect(box.x + 26f, box.y + 46f, box.width - 46f, box.height - 70f), text, u.T.BodyS, u.T.Ink);
            if (u.Button(new Rect(box.x + box.width - 150f, box.y + box.height - 40f, 134f, 30f), LineIndex < Lines.Length - 1 ? "NEXT" : "CLOSE", true)) Advance();
        }

        void DrawPause(Ui u, Game g)
        {
            Rect box = new Rect(Screen.width * 0.5f - 180f, Screen.height * 0.5f - 170f, 360f, 340f);
            u.Panel(box, "PAUSE", u.T.Neon);
            float y = box.y + 46f;
            if (u.Button(new Rect(box.x + 16f, y, box.width - 32f, 34f), "PARTY STATUS", false)) Open = PanelType.Status;
            y += 42f;
            if (u.Button(new Rect(box.x + 16f, y, box.width - 32f, 34f), "SAVE GAME", false))
            {
                g.Save("slot1");
                u.Say("Saved to slot 1.");
                ProcAudio.Confirm();
            }
            y += 42f;
            if (u.Button(new Rect(box.x + 16f, y, box.width - 32f, 34f), "LOAD GAME", false))
            {
                if (g.Load("slot1")) { u.Say("Loaded."); ProcAudio.Confirm(); }
                else u.Say("No save in slot 1.");
            }
            y += 42f;
            if (u.Button(new Rect(box.x + 16f, y, box.width - 32f, 34f), "RESUME", true)) Close();
            y += 46f;
            u.Text(new Rect(box.x + 16f, y, box.width - 32f, 40f), "Objective: " + g.Objective(), u.T.SmallS, u.T.Ink);
        }

        void DrawShop(Ui u, Game g)
        {
            Rect box = new Rect(Screen.width * 0.5f - 330f, 60f, 660f, Screen.height - 120f);
            u.Panel(box, "OKONJO EXCHANGE - MIRA OKONJO", u.T.Good);
            u.Text(new Rect(box.x + 16f, box.y + 42f, box.width - 32f, 20f), "CREDITS: " + g.Credits, u.T.BodyS, u.T.Good);

            float y = box.y + 70f;
            u.Text(new Rect(box.x + 16f, y, 300f, 18f), "FOR SALE", u.T.HeadS, u.T.Neon);
            u.Text(new Rect(box.x + 340f, y, 300f, 18f), "YOUR STOCK (SELL)", u.T.HeadS, u.T.Warn);
            y += 24f;

            int row = 0;
            foreach (ItemDef d in Items.All)
            {
                if (row >= 18) break;
                float yy = y + (row % 9) * 30f;
                float xx = (row / 9 < 2) ? box.x + 16f : box.x + 340f;
                Rect r = new Rect(xx, yy, 300f, 26f);
                if (row / 9 == 0)
                {
                    if (u.Button(r, d.Name + "  " + g.BuyPrice(d) + "cr", g.Credits >= g.BuyPrice(d)))
                    {
                        if (g.Buy(d.Id)) { u.Say("Bought " + d.Name + "."); ProcAudio.Confirm(); }
                        else u.Say("Not enough credits.");
                    }
                }
                else if (g.Count(d.Id) > 0)
                {
                    if (u.Button(r, d.Name + " x" + g.Count(d.Id) + "  " + g.SellPrice(d) + "cr", false))
                    {
                        g.Sell(d.Id);
                        u.Say("Sold " + d.Name + ".");
                        ProcAudio.Blip();
                    }
                }
                row++;
            }

            float iy = y + 9 * 30f + 16f;
            u.Text(new Rect(box.x + 16f, iy, box.width - 32f, 18f), "INVENTORY", u.T.HeadS, u.T.Neon);
            float iy2 = iy + 24f;
            foreach (ItemStack s in g.Inventory)
            {
                ItemDef d = Items.Get(s.Id);
                u.Text(new Rect(box.x + 16f, iy2, box.width - 32f, 18f), (d != null ? d.Name : s.Id) + " x" + s.Count, ui_small(u), ui.T.Ink);
                iy2 += 20f;
                if (iy2 > box.y + box.height - 60f) break;
            }

            if (u.Button(new Rect(box.x + 16f, box.y + box.height - 44f, box.width - 32f, 32f), "LEAVE", true)) Close();
        }

        GUIStyle ui_small(Ui u)
        {
            return u.T.SmallS;
        }

        void DrawInn(Ui u, Game g)
        {
            Rect box = new Rect(Screen.width * 0.5f - 220f, Screen.height * 0.5f - 150f, 440f, 300f);
            u.Panel(box, "THE EMBERLINE - POD KEEPER VESS", u.T.Bad);
            u.Text(new Rect(box.x + 16f, box.y + 46f, box.width - 32f, 60f), "Rest pods flush coolant through the party rig. Full HP and MP restoration, plus a save slate. 80 credits.", u.T.SmallS, ui.T.Ink);
            u.Text(new Rect(box.x + 16f, box.y + 112f, box.width - 32f, 20f), "CREDITS: " + g.Credits, u.T.BodyS, u.T.Good);
            float y = box.y + 140f;
            if (u.Button(new Rect(box.x + 16f, y, box.width - 32f, 34f), "REST AND SAVE - 80cr", g.Credits >= 80))
            {
                if (g.Credits >= 80)
                {
                    g.Credits -= 80;
                    g.Heal();
                    g.Save("slot1");
                    u.Say("Party restored and saved.");
                    ProcAudio.Confirm();
                }
                else u.Say("Not enough credits.");
            }
            y += 42f;
            if (u.Button(new Rect(box.x + 16f, y, box.width - 32f, 34f), "REST ONLY - 40cr", g.Credits >= 40))
            {
                if (g.Credits >= 40) { g.Credits -= 40; g.Heal(); u.Say("Party restored."); ProcAudio.Confirm(); }
                else u.Say("Not enough credits.");
            }
            y += 42f;
            if (u.Button(new Rect(box.x + 16f, y, box.width - 32f, 34f), "LEAVE", true)) Close();
        }

        void DrawWin(Ui u, Game g)
        {
            Rect box = new Rect(Screen.width * 0.5f - 300f, Screen.height * 0.5f - 190f, 600f, 380f);
            u.Panel(box, "KILN NINE IS STABLE", u.T.Good);
            u.Text(new Rect(box.x + 20f, box.y + 50f, box.width - 40f, 120f), "The MARROW-DRIVE KILN WARDEN lies broken in the ash. SELA VURN walks out of the reactor gate. Cinder Row keeps its lights on for one more shift.", u.T.BodyS, ui.T.Ink);
            string stats = string.Empty;
            foreach (PartyMember m in g.Party)
                stats += DB.HeroNames[m.Id] + "  LV " + m.Level + "   " + m.Hp + "/" + m.MaxHp + " HP   |   ";
            u.Text(new Rect(box.x + 20f, box.y + 176f, box.width - 40f, 90f), stats + "CREDITS: " + g.Credits, u.T.SmallS, ui.T.Good);
            if (u.Button(new Rect(box.x + 20f, box.y + box.height - 52f, box.width - 40f, 36f), "CONTINUE EXPLORING", true)) Close();
        }
    }
}
