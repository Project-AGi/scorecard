using System.Collections.Generic;
using UnityEngine;

namespace Emberline
{
    public class BattleCommands
    {
        public string[] Names = new string[] { "ATTACK", "FLUX", "ITEM", "DEFEND", "FLEE" };
        public int Selection;
        public bool ShowingAbilities;
        public bool ShowingItems;
        public int AbilityIndex;
        public int ItemIndex;

        public void Bind(Combatant actor)
        {
            Selection = 0;
            ShowingAbilities = false;
            ShowingItems = false;
            AbilityIndex = 0;
            ItemIndex = 0;
        }

        public void Move(int dir)
        {
            int count = 5;
            if (ShowingAbilities) count = Mathf.Max(1, CurrentAbilities().Count);
            if (ShowingItems) count = Mathf.Max(1, G.I.Inventory.Count);
            Selection = (Selection + dir + count) % count;
            ProcAudio.Blip();
        }

        public List<string> CurrentAbilities()
        {
            List<string> list = new List<string>();
            Combatant a = Actor();
            if (a == null || a.Member == null) return list;
            foreach (string ab in a.Member.Abilities())
            {
                if (ab == null) continue;
                if (Abilities.Get(ab) == null) continue;
                if (!list.Contains(ab)) list.Add(ab);
            }
            if (list.Count == 0) list.Add(null);
            return list;
        }

        public Combatant Actor()
        {
            BattleScene bs = BattleScene.I;
            return bs != null ? bs.Actor : null;
        }

        public bool Confirm(BattleScene bs)
        {
            if (bs.Actor == null) return false;
            if (ShowingAbilities)
            {
                List<string> list = CurrentAbilities();
                string id = list[Mathf.Clamp(AbilityIndex, 0, list.Count - 1)];
                AbilityDef d = Abilities.Get(id);
                if (d == null) return false;
                if (bs.Actor.Mp < d.Cost)
                {
                    if (Ui.I != null) Ui.I.Say("Not enough flux.");
                    return false;
                }
                bs.Actor.Mp -= d.Cost;
                Resolve(bs, bs.Actor, d, bs.Target);
                ShowingAbilities = false;
                return true;
            }
            if (ShowingItems)
            {
                if (G.I.Inventory.Count == 0) return false;
                ItemStack st = G.I.Inventory[Mathf.Clamp(ItemIndex, 0, G.I.Inventory.Count - 1)];
                Combatant target = bs.Allies[Mathf.Clamp(Selection, 0, bs.Allies.Count - 1)];
                if (!ItemUse.UseInBattle(bs, bs.Actor, target, st.Id))
                {
                    if (Ui.I != null) Ui.I.Say("Cannot use that now.");
                    return false;
                }
                ShowingItems = false;
                return true;
            }
            switch (Selection)
            {
                case 0:
                {
                    Combatant t = bs.Target != null && bs.Target.Alive ? bs.Target : bs.FirstFoe();
                    int dmg = bs.Damage(t, bs.Actor.Str * 3 + 6, 0, bs.Actor.Glow);
                    bs.Log = bs.Actor.Name + " strikes " + t.Name + " for " + dmg + ".";
                    return true;
                }
                case 1:
                    ShowingAbilities = true;
                    AbilityIndex = 0;
                    ProcAudio.Blip();
                    return false;
                case 2:
                    ShowingItems = true;
                    ItemIndex = 0;
                    ProcAudio.Blip();
                    return false;
                case 3:
                    bs.Actor.Defending = true;
                    bs.Actor.Gauge = -0.35f;
                    bs.Log = bs.Actor.Name + " braces behind plating.";
                    ProcAudio.Back();
                    return true;
                case 4:
                    foreach (Combatant c in bs.Foes)
                        if (c.Alive && c.Def.Boss)
                        {
                            bs.Log = "The WARDEN blocks the escape route.";
                            return false;
                        }
                    float chance = 0.45f + bs.Actor.Agi * 0.01f;
                    if (UnityEngine.Random.value < chance)
                    {
                        bs.Log = "The party breaks away.";
                        bs.EndBattle(true);
                        return true;
                    }
                    bs.Log = "Escape failed!";
                    return false;
            }
            return false;
        }

        public void Resolve(BattleScene bs, Combatant actor, AbilityDef d, Combatant forced)
        {
            if (d.Heal)
            {
                Combatant t = forced != null && forced.Alive ? forced : actor;
                int healed = bs.HealUp(t, d.Power + actor.Int * 2);
                bs.Log = actor.Name + " casts " + d.Name + ". " + t.Name + " recovers " + healed + " HP.";
            }
            else if (d.BuffStat != null)
            {
                actor.BuffStat = d.BuffStat;
                actor.BuffAmt = d.BuffAmt;
                actor.BuffTurns = d.BuffTurns;
                bs.Log = actor.Name + " uses " + d.Name + ". " + d.BuffStat + " raised.";
            }
            else if (d.Aoe)
            {
                int total = 0;
                foreach (Combatant t in bs.Foes)
                {
                    if (!t.Alive) continue;
                    total += bs.Damage(t, d.Power + actor.Int * 2, 0, d.Color);
                }
                bs.Log = actor.Name + " casts " + d.Name + " for " + total + " total damage.";
            }
            else
            {
                Combatant t = forced != null && forced.Alive ? forced : bs.FirstFoe();
                if (t == null) return;
                int total = 0;
                int hits = Mathf.Max(1, d.Hits);
                for (int i = 0; i < hits; i++)
                {
                    if (!t.Alive) break;
                    total += bs.Damage(t, d.Power + actor.Int * 2, 0, d.Color);
                }
                bs.Log = actor.Name + " casts " + d.Name + " - " + total + " damage to " + t.Name + ".";
            }
        }

        public void Draw(BattleScene bs, Ui ui)
        {
            if (bs.Actor == null || bs.Actor.Enemy) return;
            Rect panel = new Rect(10f, Screen.height - 240f, 260f, 230f);
            ui.Panel(panel, "COMMAND", ui.T.Neon);

            if (ShowingAbilities)
            {
                List<string> list = CurrentAbilities();
                float y = panel.y + 40f;
                for (int i = 0; i < list.Count; i++)
                {
                    AbilityDef d = Abilities.Get(list[i]);
                    bool hot = i == AbilityIndex;
                    Rect r = new Rect(panel.x + 12f, y, panel.width - 24f, 24f);
                    if (ui.Button(r, (d != null ? d.Name : "STRIKE") + "  " + (d != null ? d.Cost + " MP" : ""), hot)) AbilityIndex = i;
                    y += 27f;
                }
                ui.Bar(new Rect(panel.x + 12f, panel.y + panel.height - 16f, (panel.width - 24f) * Mathf.Clamp01((float)bs.Actor.Mp / Mathf.Max(1, bs.Actor.MaxMp)), 5f), ui.T.Neon, new Color(0f, 0f, 0f, 0.6f));
                return;
            }

            if (ShowingItems)
            {
                float y = panel.y + 40f;
                for (int i = 0; i < G.I.Inventory.Count && i < 6; i++)
                {
                    ItemDef d = Items.Get(G.I.Inventory[i].Id);
                    bool hot = i == ItemIndex;
                    Rect r = new Rect(panel.x + 12f, y, panel.width - 24f, 24f);
                    if (ui.Button(r, (d != null ? d.Name : G.I.Inventory[i].Id) + " x" + G.I.Inventory[i].Count, hot)) ItemIndex = i;
                    y += 27f;
                }
                return;
            }

            float yy = panel.y + 42f;
            for (int i = 0; i < Names.Length; i++)
            {
                Rect r = new Rect(panel.x + 12f, yy, panel.width - 24f, 30f);
                if (ui.Button(r, Names[i], i == Selection)) Selection = i;
                yy += 34f;
            }
        }
    }

    public static class ItemUse
    {
        public static bool CanUseInField(string id)
        {
            ItemDef d = Items.Get(id);
            return d != null && d.Kind == "consumable";
        }

        public static bool UseOnMember(Game g, PartyMember m, string id)
        {
            ItemDef d = Items.Get(id);
            if (d == null || d.Kind != "consumable") return false;
            if (g.Count(id) < 1) return false;
            if (m == null) return false;
            if (d.Heal <= 0 && d.Mana <= 0) return false;
            if (m.Hp >= m.MaxHp && m.Mp >= m.MaxMp) return false;
            g.Remove(id, 1);
            if (d.Heal > 0) m.Hp = Mathf.Min(m.MaxHp, m.Hp + d.Heal);
            if (d.Mana > 0) m.Mp = Mathf.Min(m.MaxMp, m.Mp + d.Mana);
            ProcAudio.Heal();
            if (Ui.I != null) Ui.I.Say(d.Name + " applied to " + DB.HeroNames[m.Id] + ".");
            return true;
        }

        public static bool UseInBattle(BattleScene bs, Combatant user, Combatant target, string id)
        {
            Game g = G.I;
            ItemDef d = Items.Get(id);
            if (d == null || d.Kind != "consumable") return false;
            if (g.Count(id) < 1) return false;
            if (target == null || !target.Alive) return false;
            g.Remove(id, 1);
            if (d.Heal > 0) bs.HealUp(target, d.Heal);
            if (d.Mana > 0) target.Mp = Mathf.Min(target.MaxMp, target.Mp + d.Mana);
            bs.Log = user.Name + " uses " + d.Name + " on " + target.Name + ".";
            return true;
        }

        public static List<string> Usable(Game g)
        {
            List<string> list = new List<string>();
            foreach (ItemStack s in g.Inventory)
            {
                ItemDef d = Items.Get(s.Id);
                if (d != null && d.Kind == "consumable" && !list.Contains(s.Id)) list.Add(s.Id);
            }
            return list;
        }
    }
}
