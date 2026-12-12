using System.Collections.Generic;
using UnityEngine;

namespace Emberline
{
    public class EnemyAi
    {
        public string Style;
        public int Mode;

        public void TakeTurn(Combatant foe, List<Combatant> allies, List<Combatant> foes, BattleScene bs)
        {
            foreach (Combatant c in foes)
            {
                if (c.BuffTurns <= 0) continue;
                c.BuffTurns--;
                if (c.BuffTurns <= 0) { c.BuffStat = null; c.BuffAmt = 0; }
            }

            Style = foe.Def.Id;
            List<Combatant> living = new List<Combatant>();
            foreach (Combatant c in allies) if (c.Alive) living.Add(c);
            if (living.Count == 0) return;

            if (foe.Def.Boss)
            {
                BossTurn(foe, living, foes, bs);
                return;
            }

            int roll = G.Rnd(100);

            if (Style == "crawler")
            {
                if (roll < 55 && foe.Hp < foe.MaxHp * 0.5f)
                {
                    bs.HealUp(foe, 18);
                    bs.Log = foe.Name + " knits its plating (+18 HP).";
                }
                else
                {
                    Strike(foe, RandomOf(living), bs, 1.0f);
                }
                return;
            }

            if (Style == "hound")
            {
                Strike(foe, Lowest(living), bs, 1.35f);
                if (UnityEngine.Random.value < 0.3f)
                    Strike(foe, RandomOf(living), bs, 0.6f);
                return;
            }

            if (foe.Mp >= 14 && roll < 45)
            {
                foreach (Combatant c in foes)
                {
                    if (!c.Alive || c == foe) continue;
                    if (c.Hp >= c.MaxHp * 0.5f) continue;
                    bs.HealUp(c, 30);
                    foe.Mp -= 14;
                    bs.Log = foe.Name + " repairs " + c.Name + " (+30 HP).";
                    return;
                }
                Combatant t = RandomOf(living);
                int dmg = bs.Damage(t, foe.Int * 3 + 8, 0, new Color(0.3f, 0.85f, 1f));
                foe.Mp -= 14;
                bs.Log = foe.Name + " looses a flux bolt at " + t.Name + " for " + dmg + ".";
                return;
            }

            Strike(foe, Lowest(living), bs, 1.0f);
        }

        void BossTurn(Combatant foe, List<Combatant> living, List<Combatant> foes, BattleScene bs)
        {
            Mode = G.Rnd(100) < 35 ? 1 : 0;
            if (Mode == 1)
            {
                foreach (Combatant c in living)
                {
                    if (!c.Alive) continue;
                    bs.Damage(c, foe.Str * 2 + 14, 0, new Color(1f, 0.42f, 0.08f));
                }
                bs.Shake = 0.9f;
                bs.Log = foe.Name + " vents a scalding blast across the party!";
                return;
            }

            if (foe.Mp >= 25)
            {
                foreach (Combatant c in foes)
                {
                    if (!c.Alive) continue;
                    bs.HealUp(c, 40);
                }
                foe.Mp -= 25;
                bs.Log = foe.Name + " redraws its marrow-drive (+40 HP to allies).";
                return;
            }

            Combatant t = Lowest(living);
            Strike(foe, t, bs, 1.25f);
            if (UnityEngine.Random.value < 0.35f)
            {
                t.BuffStat = "Res";
                t.BuffAmt = -4;
                t.BuffTurns = 2;
                bs.Log = t.Name + " is scorched (-4 Resolve).";
            }
        }

        void Strike(Combatant foe, Combatant target, BattleScene bs, float mult)
        {
            if (target == null || !target.Alive) return;
            int power = Mathf.RoundToInt((foe.Str * 3 + 4) * mult);
            int dmg = bs.Damage(target, power, 0, foe.Def.Glow);
            target.Defending = false;
            bs.Log = foe.Name + " hits " + target.Name + " for " + dmg + ".";
            if (!target.Alive && Ui.I != null) Ui.I.Say(target.Name + " falls.");
        }

        static Combatant Lowest(List<Combatant> list)
        {
            Combatant best = null;
            foreach (Combatant c in list)
            {
                if (!c.Alive) continue;
                if (best == null || (float)c.Hp / c.MaxHp < (float)best.Hp / best.MaxHp) best = c;
            }
            return best;
        }

        static Combatant RandomOf(List<Combatant> list)
        {
            List<Combatant> alive = new List<Combatant>();
            foreach (Combatant c in list) if (c.Alive) alive.Add(c);
            if (alive.Count == 0) return null;
            return alive[G.Rnd(alive.Count)];
        }
    }
}
