using UnityEngine;
using System;
using System.Collections.Generic;

namespace Slagspire
{
    public enum GS { Explore, Battle, Menu, Dialogue }

    [Serializable]
    public class HeroUnit
    {
        public string id;
        public int level = 1;
        public int xp = 0;
        public int hp;
        public int mp;
        public int baseAtk, baseDef, baseSpd;
        public string weapon;
        public string armor;
        public string coreA;
        public string coreB;
        public bool alive = true;

        [NonSerialized] public HeroDef def;
        [NonSerialized] public int maxHP, maxMP, atk, def_, spd;

        public List<string> KnownAbilities()
        {
            List<string> r = new List<string>();
            if (def != null)
                foreach (string a in def.abilityIds)
                    if (a != null && !r.Contains(a)) r.Add(a);
            if (!string.IsNullOrEmpty(coreA))
            {
                CoreDef c = GameDB.Core(coreA);
                if (c != null && !string.IsNullOrEmpty(c.abilityId) && !r.Contains(c.abilityId)) r.Add(c.abilityId);
            }
            if (!string.IsNullOrEmpty(coreB))
            {
                CoreDef c = GameDB.Core(coreB);
                if (c != null && !string.IsNullOrEmpty(c.abilityId) && !r.Contains(c.abilityId)) r.Add(c.abilityId);
            }
            return r;
        }
    }

    public class GameManager : MonoBehaviour
    {
        public static GameManager Instance;

        public GS state = GS.Explore;
        public int credits = 120;
        public int questStage = 0;
        public string questObjective = "";
        public PlayerController player;
        public HUD hud;
        public float playSeconds = 0f;

        public List<HeroUnit> party = new List<HeroUnit>();
        public Dictionary<string,int> inv = new Dictionary<string,int>();

        public string[] areaNames = new string[]{ "Rustgate Warrens", "Combine Works", "Ferrous Bloom Reactor" };

        void Awake()
        {
            if (Instance != null && Instance != this) { Destroy(gameObject); return; }
            Instance = this;
            DontDestroyOnLoad(gameObject);
        }

        void Start()
        {
            if (party.Count == 0)
                NewGame();
            hud = FindObjectOfType<HUD>();
        }

        void Update()
        {
            if (state == GS.Explore) playSeconds += Time.deltaTime;
        }

        public void NewGame()
        {
            party.Clear();
            inv.Clear();
            credits = 140;
            questStage = 0;
            playSeconds = 0f;
            AddHero("kray", "w_kray", "a_kray");
            AddHero("nyx", "w_nyx", "a_nyx");
            AddHero("brisk", "w_brisk", "a_brisk");
            AddItem("potion", 4);
            AddItem("ether", 2);
            AddItem("core_plate", 1);
            SetQuest(0);
            RecalcAll();
            foreach (HeroUnit h in party) { h.hp = h.maxHP; h.mp = h.maxMP; }
        }

        public void AddHero(string id, string wid, string aid)
        {
            HeroUnit h = new HeroUnit();
            h.id = id;
            h.def = GameDB.Hero(id);
            h.baseAtk = h.def.baseAtk;
            h.baseDef = h.def.baseDef;
            h.baseSpd = h.def.baseSpd;
            h.weapon = wid;
            h.armor = aid;
            h.alive = true;
            party.Add(h);
            Recalc(h);
            h.hp = h.maxHP;
            h.mp = h.maxMP;
        }

        public void Recalc(HeroUnit h)
        {
            if (h == null || h.def == null) return;
            int hpBonus = (h.level - 1) * 11;
            int mpBonus = (h.level - 1) * 5;
            int atkB = (h.level - 1) * 3;
            int defB = (h.level - 1) * 2;
            int spdB = (h.level - 1);
            int atk = h.baseAtk + atkB;
            int df = h.baseDef + defB;
            int sp = h.baseSpd + spdB;
            int mhp = h.def.baseHP + hpBonus;
            int mmp = h.def.baseMP + mpBonus;
            ApplyGear(h, ref atk, ref df, ref sp, ref mhp, ref mmp);
            if (h.weapon != null) { ItemDef w = GameDB.Item(h.weapon); if (w != null) ApplyStat(w.stat, w.statValue, ref atk, ref df, ref sp, ref mhp, ref mmp); }
            if (h.armor != null) { ItemDef a = GameDB.Item(h.armor); if (a != null) ApplyStat(a.stat, a.statValue, ref atk, ref df, ref sp, ref mhp, ref mmp); }
            if (h.coreA != null) { CoreDef c = GameDB.Core(h.coreA); if (c != null) ApplyStat(c.stat, c.statValue, ref atk, ref df, ref sp, ref mhp, ref mmp); }
            if (h.coreB != null) { CoreDef c = GameDB.Core(h.coreB); if (c != null) ApplyStat(c.stat, c.statValue, ref atk, ref df, ref sp, ref mhp, ref mmp); }
            int oldMhp = h.maxHP, oldMmp = h.maxMP;
            h.maxHP = mhp; h.maxMP = mmp; h.atk = atk; h.def_ = df; h.spd = sp;
            if (h.hp > h.maxHP) h.hp = h.maxHP;
            if (h.mp > h.maxMP) h.mp = h.maxMP;
            if (oldMhp == 0) h.hp = h.maxHP;
            if (oldMmp == 0) h.mp = h.maxMP;
        }

        static void ApplyStat(StatKind s, int v, ref int atk, ref int df, ref int sp, ref int mhp, ref int mmp)
        {
            if (v == 0) return;
            if (s == StatKind.Attack) atk += v;
            else if (s == StatKind.Defense) df += v;
            else if (s == StatKind.Speed) sp += v;
            else if (s == StatKind.MaxHP) mhp += v;
            else if (s == StatKind.MaxMP) mmp += v;
        }

        public void ApplyGear(HeroUnit h, ref int atk, ref int df, ref int sp, ref int mhp, ref int mmp)
        {
            ItemDef w = h.weapon != null ? GameDB.Item(h.weapon) : null;
            if (w != null) { atk += w.atk; df += w.def; }
            ItemDef a = h.armor != null ? GameDB.Item(h.armor) : null;
            if (a != null) { atk += a.atk; df += a.def; }
        }

        public void RecalcAll()
        {
            foreach (HeroUnit h in party) Recalc(h);
        }

        public void AddItem(string id, int n)
        {
            int c;
            inv.TryGetValue(id, out c);
            inv[id] = c + n;
        }

        public bool HasItem(string id)
        {
            int c;
            inv.TryGetValue(id, out c);
            return c > 0;
        }

        public bool RemoveItem(string id, int n)
        {
            int c;
            inv.TryGetValue(id, out c);
            if (c < n) return false;
            if (c - n <= 0) inv.Remove(id); else inv[id] = c - n;
            return true;
        }

        public void SetQuest(int stage)
        {
            questStage = stage;
            if (stage == 0) questObjective = "Speak with Marn Hobb at the Rustgate scrap yard.";
            else if (stage == 1) questObjective = "Recover the Warden Core from the Ferrous Bloom Reactor.";
            else if (stage == 2) questObjective = "Return the Warden Core to Marn Hobb in Rustgate.";
            else questObjective = "The ward is quiet. Explore Slagspire freely.";
        }

        public void AdvanceQuest()
        {
            SetQuest(questStage + 1);
        }

        public void GrantXp(int xp)
        {
            foreach (HeroUnit h in party)
            {
                if (!h.alive) continue;
                h.xp += xp;
                while (h.xp >= GameDB.XpForLevel(h.level) && h.level < 20)
                {
                    h.xp -= GameDB.XpForLevel(h.level);
                    h.level++;
                    Recalc(h);
                    h.hp = h.maxHP;
                    h.mp = h.maxMP;
                }
            }
        }

        public void RespawnAtHotel()
        {
            foreach (HeroUnit h in party)
            {
                h.alive = true;
                h.hp = h.maxHP;
                h.mp = h.maxMP;
            }
            if (player != null) player.Respawn();
            state = GS.Explore;
        }

        public SaveData BuildSave(Vector3 pos)
        {
            SaveData s = new SaveData();
            s.posX = pos.x; s.posY = pos.y; s.posZ = pos.z;
            s.credits = credits;
            s.questStage = questStage;
            s.playSeconds = playSeconds;
            s.party = new List<HeroSave>();
            foreach (HeroUnit h in party)
            {
                HeroSave hs = new HeroSave();
                hs.id = h.id; hs.level = h.level; hs.xp = h.xp; hs.hp = h.hp; hs.mp = h.mp;
                hs.weapon = h.weapon; hs.armor = h.armor; hs.coreA = h.coreA; hs.coreB = h.coreB;
                s.party.Add(hs);
            }
            s.items = new List<InvEntry>();
            foreach (KeyValuePair<string,int> kv in inv)
            {
                s.items.Add(new InvEntry { id = kv.Key, count = kv.Value });
            }
            return s;
        }

        public void ApplySave(SaveData s)
        {
            credits = s.credits;
            playSeconds = s.playSeconds;
            inv.Clear();
            foreach (InvEntry e in s.items) inv[e.id] = e.count;
            party.Clear();
            foreach (HeroSave hs in s.party)
            {
                HeroUnit h = new HeroUnit();
                h.id = hs.id;
                h.def = GameDB.Hero(hs.id);
                h.level = hs.level;
                h.xp = hs.xp;
                h.weapon = hs.weapon;
                h.armor = hs.armor;
                h.coreA = hs.coreA;
                h.coreB = hs.coreB;
                h.alive = true;
                party.Add(h);
                Recalc(h);
                h.hp = hs.hp; h.mp = hs.mp;
            }
            SetQuest(s.questStage);
            if (player != null) player.SetPosition(new Vector3(s.posX, s.posY, s.posZ));
            state = GS.Explore;
        }
    }

    [Serializable]
    public class HeroSave { public string id; public int level; public int xp; public int hp; public int mp; public string weapon; public string armor; public string coreA; public string coreB; }

    [Serializable]
    public class InvEntry { public string id; public int count; }

    [Serializable]
    public class SaveData
    {
        public int version = 1;
        public float posX, posY, posZ;
        public int credits;
        public int questStage;
        public float playSeconds;
        public List<HeroSave> party = new List<HeroSave>();
        public List<InvEntry> items = new List<InvEntry>();
    }
}
