using System.Collections.Generic;
using UnityEngine;

namespace Emberline
{
    public class Combatant
    {
        public bool Enemy;
        public int Index;
        public PartyMember Member;
        public EnemyDef Def;
        public int Hp, Mp;
        public float Gauge;
        public bool Ready;
        public bool Defending;
        public int BuffTurns;
        public string BuffStat;
        public int BuffAmt;

        public int MaxHp { get { return Enemy ? Def.Hp : Member.MaxHp; } }
        public int MaxMp { get { return Enemy ? Def.Mp : Member.MaxMp; } }
        public int Str { get { return (Enemy ? Def.Str : Member.Str) + (BuffStat == "Str" ? BuffAmt : 0); } }
        public int Int { get { return Enemy ? Def.Int : Member.Int; } }
        public int Res { get { return (Enemy ? Def.Res : Member.Res) + (BuffStat == "Res" ? BuffAmt : 0); } }
        public int Agi { get { return Enemy ? Def.Agi : Member.Agi; } }
        public string Name { get { return Enemy ? Def.Name : DB.HeroNames[Member.Id]; } }
        public Color Glow { get { return Enemy ? Def.Glow : DB.HeroColor[Member.Id]; } }
        public bool Alive { get { return Hp > 0; } }
    }

    public class BattleScene : MonoBehaviour
    {
        public static Vector3 ArenaAnchor = new Vector3(0f, 0f, -120f);
        public static BattleScene I;

        public List<Combatant> Allies = new List<Combatant>();
        public List<Combatant> Foes = new List<Combatant>();
        public bool Active;
        public Combatant Actor;
        public Combatant Target;
        public string Phase = "none";
        public string Log = string.Empty;
        public float Shake;
        public float Flash;
        public bool Won;
        public bool Lost;
        public int RewardXp;
        public int RewardCredits;
        public bool Leveled;
        public Vector3 ReturnPos;
        public float Transition;
        public bool Transitioning;
        public int RandomSteps;

        public BattleCommands Commands;
        public EnemyAi Ai;

        void Awake()
        {
            I = this;
        }

        public void StartBattle(List<string> enemyIds, Vector3 returnPos, bool scripted)
        {
            if (Active) return;
            ReturnPos = returnPos;
            Transitioning = true;
            Transition = 0f;
            Mode.Scene = "battle";
            Mode.Locked = true;
            Foes.Clear();
            foreach (string id in enemyIds)
            {
                EnemyDef d = null;
                foreach (EnemyDef e in Enemies.All)
                    if (e.Id == id) { d = e; break; }
                if (d == null) continue;
                Combatant c = new Combatant();
                c.Enemy = true;
                c.Def = d;
                c.Hp = d.Hp;
                c.Mp = d.Mp;
                c.Index = Foes.Count;
                c.Gauge = UnityEngine.Random.Range(0f, 0.4f);
                Foes.Add(c);
            }
            Allies.Clear();
            for (int i = 0; i < G.I.Party.Count; i++)
            {
                Combatant c = new Combatant();
                c.Enemy = false;
                c.Member = G.I.Party[i];
                c.Index = i;
                c.Hp = c.Member.Hp;
                c.Mp = c.Member.Mp;
                c.Gauge = UnityEngine.Random.Range(0f, 0.3f);
                Allies.Add(c);
            }
            Active = true;
            Won = false;
            Lost = false;
            Commands = new BattleCommands();
            Ai = new EnemyAi();
            Log = scripted ? "AMBUSH! " + Foes[0].Name + " blocks the way." : Foes[0].Name + " attacks!";
            ProcAudio.Mood("battle");
            ProcAudio.Sting(false);
        }

        public void Update()
        {
            if (!Active) return;
            if (Transitioning)
            {
                Transition += Time.deltaTime * 2.2f;
                if (Transition >= 1f)
                {
                    Transitioning = false;
                    Transition = 1f;
                    Phase = "atb";
                }
                return;
            }
            if (Shake > 0f) Shake = Mathf.Max(0f, Shake - Time.deltaTime * 3f);
            if (Flash > 0f) Flash = Mathf.Max(0f, Flash - Time.deltaTime * 4f);
            if (Phase == "atb") TickAtb();
        }

        void TickAtb()
        {
            Combatant best = null;
            foreach (Combatant c in Allies) if (c.Alive) Tick(c);
            foreach (Combatant c in Foes) if (c.Alive) Tick(c);
            foreach (Combatant c in Allies)
                if (c.Alive && c.Ready && (best == null || c.Gauge > best.Gauge)) best = c;
            foreach (Combatant c in Foes)
                if (c.Alive && c.Ready && (best == null || c.Gauge > best.Gauge)) best = c;

            if (best != null)
            {
                Actor = best;
                best.Ready = false;
                best.Gauge = 0f;
                if (best.Enemy)
                {
                    Phase = "enemy";
                    Ai.TakeTurn(best, Allies, Foes, this);
                }
                else
                {
                    Phase = "command";
                    Commands.Bind(best);
                    Target = FirstFoe();
                }
            }
            CheckEnd();
        }

        void Tick(Combatant c)
        {
            if (c.Ready) return;
            float speed = 0.06f + c.Agi * 0.006f;
            c.Gauge += speed * Time.deltaTime * 6f;
            if (c.Gauge >= 1f) { c.Gauge = 1f; c.Ready = true; }
        }

        public Combatant FirstFoe()
        {
            foreach (Combatant c in Foes) if (c.Alive) return c;
            return null;
        }

        public void ApplyParty()
        {
            foreach (Combatant c in Allies)
            {
                if (c.Member == null) continue;
                c.Member.Hp = c.Hp;
                c.Member.Mp = c.Mp;
            }
        }

        public int Damage(Combatant t, int power, int pierce, Color col)
        {
            if (t == null) return 0;
            int res = t.Defending ? t.Res + 8 : t.Res;
            int dmg = Mathf.Max(1, Mathf.RoundToInt(power - res * 0.5f - pierce));
            t.Hp = Mathf.Max(0, t.Hp - dmg);
            if (!t.Alive && !t.Enemy) t.Member.Hp = 0;
            Shake = Mathf.Max(Shake, 0.4f);
            Flash = 1f;
            CameraController cc = FindObjectOfType<CameraController>();
            if (cc != null) cc.Shake(dmg > 40 ? 0.5f : 0.25f);
            ProcAudio.Hit(dmg > 40);
            return dmg;
        }

        public int HealUp(Combatant t, int amount)
        {
            if (t == null) return 0;
            int before = t.Hp;
            t.Hp = Mathf.Min(t.MaxHp, t.Hp + amount);
            ProcAudio.Heal();
            return t.Hp - before;
        }

        public void CheckEnd()
        {
            bool foesDown = true;
            bool alliesDown = true;
            foreach (Combatant c in Foes) if (c.Alive) foesDown = false;
            foreach (Combatant c in Allies) if (c.Alive) alliesDown = false;
            if (foesDown) EndBattle(true);
            else if (alliesDown) EndBattle(false);
        }

        public void EndBattle(bool victory)
        {
            if (!Active) return;
            Active = false;
            ApplyParty();
            Won = victory;
            Lost = !victory;
            ProcAudio.Mood("world");
            if (victory)
            {
                RewardXp = 0;
                RewardCredits = 0;
                foreach (Combatant c in Foes)
                {
                    RewardXp += c.Def.Xp;
                    RewardCredits += c.Def.Credits;
                }
                Leveled = G.I.GainXp(RewardXp);
                G.I.Credits += RewardCredits;
                ProcAudio.Sting(true);
                QuestDirector.OnVictory(Foes);
            }
            else
            {
                ProcAudio.Sting(false);
            }
            if (Ui.I != null)
                Ui.I.Say(victory ? "Victory. +" + RewardXp + " XP, +" + RewardCredits + " credits." : "The party is down...");
        }

        public void ReturnToWorld()
        {
            Active = false;
            Phase = "none";
            Mode.Scene = "world";
            Mode.Locked = false;
            PlayerController pc = FindObjectOfType<PlayerController>();
            if (pc != null)
            {
                pc.transform.position = ReturnPos;
                CameraController cc = FindObjectOfType<CameraController>();
                if (cc != null) cc.Cut();
            }
            ProcAudio.Mood("world");
        }

        public void RandomEncounter()
        {
            if (Mode.Locked || Active) return;
            RandomSteps++;
            if (RandomSteps < 26) return;
            RandomSteps = 0;
            PlayerController pc = FindObjectOfType<PlayerController>();
            if (pc == null) return;
            bool sump = pc.transform.position.z > 28f;
            List<string> ids = new List<string>();
            int n = sump ? 3 : 2;
            for (int i = 0; i < n; i++)
            {
                int pick = G.Rnd(sump ? 3 : 2);
                ids.Add(sump ? (pick == 0 ? "crawler" : (pick == 1 ? "hound" : "enforcer")) : (pick == 0 ? "hound" : "enforcer"));
            }
            StartBattle(ids, pc.transform.position, false);
        }
    }

    public class DeathRespawn : MonoBehaviour
    {
        public bool Dead;
        public float Timer;
        public Vector3 PodPoint = new Vector3(22f, 0f, -1f);

        void Update()
        {
            Game g = G.I;
            if (g == null) return;

            BattleScene bs = FindObjectOfType<BattleScene>();
            bool partyDown = true;
            foreach (PartyMember m in g.Party)
                if (m.Hp > 0) { partyDown = false; break; }

            if (bs != null && bs.Active && partyDown)
            {
                if (!Dead)
                {
                    Dead = true;
                    Timer = 1.6f;
                    if (Ui.I != null) Ui.I.Say("The party is down. Dragged back to the Emberline pod.");
                }
                Timer -= Time.deltaTime;
                if (Timer <= 0f)
                {
                    bs.EndBattle(false);
                    Respawn();
                }
                return;
            }

            if (!Dead && partyDown && Mode.Scene == "world")
            {
                Dead = true;
                Timer = 1.2f;
                return;
            }
            if (Dead && !partyDown) Dead = false;
            if (Dead)
            {
                Timer -= Time.deltaTime;
                if (Timer <= 0f) Respawn();
            }
        }

        public void Respawn()
        {
            Game g = G.I;
            Dead = false;
            Timer = 0f;
            if (g == null) return;
            g.Revive();
            int lost = Mathf.Min(g.Credits, 60);
            g.Credits -= lost;
            PlayerController pc = FindObjectOfType<PlayerController>();
            if (pc != null)
            {
                pc.transform.position = PodPoint;
                g.LastPos = PodPoint;
                CameraController cc = FindObjectOfType<CameraController>();
                if (cc != null) cc.Cut();
            }
            Mode.Scene = "world";
            Mode.Locked = false;
            ProcAudio.Mood("world");
            if (Ui.I != null) Ui.I.Say("Restored at THE EMBERLINE pod. Credits lost: " + lost);
        }
    }
}
