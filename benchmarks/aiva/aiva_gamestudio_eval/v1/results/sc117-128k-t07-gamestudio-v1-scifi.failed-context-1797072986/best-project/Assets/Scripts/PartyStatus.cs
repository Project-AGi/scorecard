using System.Collections.Generic;
using UnityEngine;

namespace Emberline
{
    public class PartyStatus
    {
        public int Selected;
        public int Tab;
        public string[] Tabs = new string[] { "STATUS", "GEAR", "CORES", "ITEMS" };

        public void Draw(Game g, Ui ui)
        {
            Rect root = new Rect(Screen.width * 0.5f - 360f, 70f, 720f, Screen.height - 140f);
            ui.Panel(root, "PARTY STATUS", ui.T.Neon);

            float tabY = root.y + 42f;
            for (int i = 0; i < Tabs.Length; i++)
            {
                Rect r = new Rect(root.x + 12f + i * 130f, tabY, 122f, 26f);
                if (ui.Button(r, Tabs[i], i == Tab)) Tab = i;
            }

            float rowY = tabY + 34f;
            for (int i = 0; i < g.Party.Count; i++)
            {
                PartyMember m = g.Party[i];
                Rect row = new Rect(root.x + 12f, rowY, 220f, 62f);
                ui.DrawFrame(row, DB.HeroColor[i]);
                ui.Text(new Rect(row.x + 8f, row.y + 4f, row.width - 16f, 18f), DB.HeroNames[i], ui.T.HeadS, DB.HeroColor[i]);
                ui.Text(new Rect(row.x + 8f, row.y + 24f, row.width - 16f, 16f), DB.HeroRoles[i] + "  LV " + m.Level, ui.T.SmallS, ui.T.Ink);
                ui.Bar(new Rect(row.x + 8f, row.y + 44f, row.width - 16f, 5f), (float)m.Hp / m.MaxHp, ui.T.Good, new Color(0f, 0f, 0f, 0.7f));
                ui.Bar(new Rect(row.x + 8f, row.y + 51f, row.width - 16f, 4f), (float)m.Mp / Mathf.Max(1, m.MaxMp), ui.T.Neon, new Color(0f, 0f, 0f, 0.7f));
                if (ui.Button(new Rect(row.x + row.width - 46f, row.y + 4f, 40f, 18f), "VIEW", i == Selected)) Selected = i;
                rowY += 68f;
            }

            PartyMember sel = g.Hero(Selected);
            if (sel == null) return;
            Rect detail = new Rect(root.x + 244f, tabY + 34f, root.width - 256f, 300f);
            ui.DrawFrame(detail, ui.T.Warn);

            if (Tab == 0)
            {
                ui.Text(new Rect(detail.x + 12f, detail.y + 12f, detail.width - 24f, 22f), DB.HeroNames[Selected] + "  LEVEL " + sel.Level, ui.T.HeadS, ui.T.Warn);
                ui.Text(new Rect(detail.x + 12f, detail.y + 40f, detail.width - 24f, 20f), "HP " + sel.Hp + "/" + sel.MaxHp + "   MP " + sel.Mp + "/" + sel.MaxMp, ui.T.BodyS, ui.T.Ink);
                ui.Text(new Rect(detail.x + 12f, detail.y + 64f, detail.width - 24f, 20f), "XP " + sel.Xp + "/" + DB.XpToNext(sel.Level), ui.T.BodyS, ui.T.Ink);
                ui.Text(new Rect(detail.x + 12f, detail.y + 88f, detail.width - 24f, 18f), "STRENGTH " + sel.Str + "   INTELLECT " + sel.Int, ui.T.SmallS, ui.T.Ink);
                ui.Text(new Rect(detail.x + 12f, detail.y + 110f, detail.width - 24f, 18f), "RESOLVE " + sel.Res + "   AGILITY " + sel.Agi, ui.T.SmallS, ui.T.Ink);
                ui.Text(new Rect(detail.x + 12f, detail.y + 136f, detail.width - 24f, 18f), "WEAPON: " + NameOf(sel.Weapon), ui.T.SmallS, ui.T.Ink);
                ui.Text(new Rect(detail.x + 12f, detail.y + 158f, detail.width - 24f, 18f), "ARMOUR: " + NameOf(sel.Armor), ui.T.SmallS, ui.T.Ink);
                ui.Text(new Rect(detail.x + 12f, detail.y + 186f, detail.width - 24f, 90f), "Abilities from gear and socketed cores: " + AbilityList(sel), ui.T.SmallS, ui.T.Ink);
            }
            else if (Tab == 1)
            {
                DrawGear(g, ui, sel, detail);
            }
            else if (Tab == 2)
            {
                DrawCores(g, ui, sel, detail);
            }
            else
            {
                ui.Text(new Rect(detail.x + 12f, detail.y + 12f, detail.width - 24f, 20f), "SHARED INVENTORY - " + g.Credits + " CREDITS", ui.T.HeadS, ui.T.Good);
                float y = detail.y + 40f;
                for (int i = 0; i < g.Inventory.Count && i < 8; i++)
                {
                    ItemDef d = Items.Get(g.Inventory[i].Id);
                    ui.Text(new Rect(detail.x + 12f, y, detail.width - 24f, 18f), (d != null ? d.Name : g.Inventory[i].Id) + " x" + g.Inventory[i].Count + "  -  " + (d != null ? d.Desc : ""), ui.T.SmallS, ui.T.Ink);
                    y += 22f;
                }
            }
        }

        void DrawGear(Game g, Ui ui, PartyMember m, Rect detail)
        {
            ui.Text(new Rect(detail.x + 12f, detail.y + 12f, detail.width - 24f, 20f), "EQUIPMENT - " + DB.HeroNames[m.Id], ui.T.HeadS, ui.T.Neon);
            ui.Text(new Rect(detail.x + 12f, detail.y + 40f, detail.width - 24f, 18f), "WEAPON: " + NameOf(m.Weapon), ui.T.BodyS, ui.T.Ink);
            ui.Text(new Rect(detail.x + 12f, detail.y + 62f, detail.width - 24f, 18f), "ARMOUR: " + NameOf(m.Armor), ui.T.BodyS, ui.T.Ink);
            float y = detail.y + 92f;
            foreach (ItemDef d in Items.All)
            {
                if (d.Kind != "weapon" && d.Kind != "armor") continue;
                if (g.Count(d.Id) < 1) continue;
                Rect r = new Rect(detail.x + 12f, y, detail.width - 24f, 24f);
                if (ui.Button(r, "EQUIP " + d.Name + " x" + g.Count(d.Id), false))
                {
                    g.Equip(m, d.Kind == "weapon" ? "weapon" : "armor", d.Id);
                    ProcAudio.Confirm();
                }
                y += 27f;
                if (y > detail.y + detail.height - 34f) break;
            }
            if (ui.Button(new Rect(detail.x + 12f, detail.y + detail.height - 34f, detail.width - 24f, 26f), "UNEQUIP ALL", false))
            {
                g.Unequip(m, "weapon");
                g.Unequip(m, "armor");
                ProcAudio.Back();
            }
        }

        void DrawCores(Game g, Ui ui, PartyMember m, Rect detail)
        {
            ui.Text(new Rect(detail.x + 12f, detail.y + 12f, detail.width - 24f, 20f), "FLUXCORE SOCKETS - " + DB.HeroNames[m.Id], ui.T.HeadS, ui.T.Neon);
            for (int s = 0; s < 3; s++)
            {
                Rect slot = new Rect(detail.x + 12f, detail.y + 42f + s * 40f, detail.width - 24f, 34f);
                CoreDef cd = Cores.Get(m.Cores[s]);
                ui.DrawFrame(slot, cd != null ? cd.Color : new Color(0.3f, 0.3f, 0.35f));
                ui.Text(new Rect(slot.x + 8f, slot.y + 6f, slot.width - 60f, 20f), "SOCKET " + (s + 1) + ": " + (cd != null ? cd.Name : "EMPTY"), ui.T.BodyS, cd != null ? cd.Color : ui.T.Ink);
                if (ui.Button(new Rect(slot.x + slot.width - 50f, slot.y + 6f, 42f, 22f), "PULL", false))
                {
                    g.Unsocket(m, s);
                    ProcAudio.Back();
                }
            }
            float y = detail.y + 168f;
            foreach (CoreDef cd in Cores.All)
            {
                if (g.Count(cd.Id) < 1) continue;
                Rect r = new Rect(detail.x + 12f, y, detail.width - 24f, 24f);
                if (ui.Button(r, "SOCKET " + cd.Name, false))
                {
                    int free = -1;
                    for (int s = 0; s < 3; s++) if (m.Cores[s] == null) { free = s; break; }
                    if (free < 0) free = 0;
                    g.Socket(m, free, cd.Id);
                    ProcAudio.Confirm();
                }
                y += 27f;
                if (y > detail.y + detail.height - 30f) break;
            }
        }

        static string NameOf(string id)
        {
            ItemDef d = Items.Get(id);
            return d != null ? d.Name : "-";
        }

        static string AbilityList(PartyMember m)
        {
            List<string> list = m.Abilities();
            string s = string.Empty;
            for (int i = 0; i < list.Count; i++)
            {
                AbilityDef d = Abilities.Get(list[i]);
                s += (d != null ? d.Name : "STRIKE");
                if (i < list.Count - 1) s += ", ";
            }
            return s;
        }
    }
}
