using System.Collections.Generic;
using UnityEngine;

namespace Emberline
{
    public class GameState
    {
        public int[] Levels = new int[3];
        public int[] Xp = new int[3];
        public int[] Hp = new int[3];
        public int[] Mp = new int[3];
        public string[] Weapon = new string[3];
        public string[] Armor = new string[3];
        public string[][] Cores = new string[3][];
        public List<ItemStack> Inv = new List<ItemStack>();
        public int Credits;
        public QuestStage Quest;
        public Vector3 Pos;
        public string Scene = "world";
    }

    public class Game : MonoBehaviour
    {
        public static Game Instance;

        public List<PartyMember> Party = new List<PartyMember>();
        public List<ItemStack> Inventory = new List<ItemStack>();
        public int Credits = 250;
        public QuestStage Quest = QuestStage.Intro;
        public Vector3 LastPos = Vector3.zero;
        public bool WorldReady;
        public bool ShopOpen;
        public bool MenuOpen;
        public bool Busy;

        void Awake()
        {
            Instance = this;
            G.I = this;
            DontDestroyOnLoad(gameObject);
        }

        public PartyMember Hero(int i) { return (i >= 0 && i < Party.Count) ? Party[i] : null; }

        public void NewGame()
        {
            Party.Clear();
            Inventory.Clear();
            Credits = 250;
            Quest = QuestStage.Intro;
            for (int i = 0; i < 3; i++)
            {
                PartyMember p = new PartyMember();
                p.Id = i;
                p.Level = 1;
                p.BaseStr = DB.StrFor(1); p.BaseInt = DB.IntFor(1); p.BaseRes = DB.ResFor(1); p.BaseAgi = DB.AgiFor(1);
                p.Weapon = i == 0 ? "w_breaker" : (i == 1 ? "w_coil" : "w_cleaver");
                p.Armor = i == 0 ? "a_rig" : (i == 1 ? "a_coat" : "a_run");
                p.Cores = new string[3] { null, null, null };
                p.Hp = p.MaxHp; p.Mp = p.MaxMp;
                Party.Add(p);
            }
            Party[0].Cores[0] = "core_surge";
            Party[1].Cores[0] = "core_rift";
            Party[2].Cores[0] = "core_plate";
            Add("gel", 4); Add("cell", 3); Add("stim", 2);
        }

        public void Heal()
        {
            foreach (PartyMember p in Party) { p.Hp = p.MaxHp; p.Mp = p.MaxMp; }
        }

        public void Revive()
        {
            foreach (PartyMember p in Party)
            {
                p.Hp = Mathf.Max(1, Mathf.RoundToInt(p.MaxHp * 0.4f));
                p.Mp = Mathf.Max(p.Mp, Mathf.RoundToInt(p.MaxMp * 0.3f));
            }
        }

        public int Count(string id)
        {
            int n = 0;
            foreach (ItemStack s in Inventory) if (s.Id == id) n += s.Count;
            return n;
        }

        public void Add(string id, int n)
        {
            foreach (ItemStack s in Inventory) if (s.Id == id) { s.Count += n; return; }
            Inventory.Add(new ItemStack(id, n));
        }

        public bool Remove(string id, int n)
        {
            if (Count(id) < n) return false;
            for (int i = Inventory.Count - 1; i >= 0; i--)
            {
                ItemStack s = Inventory[i];
                if (s.Id != id) continue;
                int take = Mathf.Min(n, s.Count);
                s.Count -= take; n -= take;
                if (s.Count <= 0) Inventory.RemoveAt(i);
                if (n <= 0) return true;
            }
            return true;
        }

        public int BuyPrice(ItemDef d) { return Mathf.Max(10, d.Price); }
        public int SellPrice(ItemDef d) { return Mathf.Max(4, Mathf.RoundToInt(d.Price * 0.45f)); }

        public bool Buy(string id)
        {
            ItemDef d = Items.Get(id);
            if (d == null) return false;
            int cost = BuyPrice(d);
            if (Credits < cost) return false;
            Credits -= cost;
            Add(id, 1);
            return true;
        }

        public bool Sell(string id)
        {
            ItemDef d = Items.Get(id);
            if (d == null || Count(id) < 1) return false;
            Remove(id, 1);
            Credits += SellPrice(d);
            return true;
        }

        public bool UseOn(PartyMember t, string id)
        {
            ItemDef d = Items.Get(id);
            if (d == null || Count(id) < 1) return false;
            if (d.Kind != "consumable") return false;
            if (t == null) return false;
            Remove(id, 1);
            if (d.Heal > 0) t.Hp = Mathf.Min(t.MaxHp, t.Hp + d.Heal);
            if (d.Mana > 0) t.Mp = Mathf.Min(t.MaxMp, t.Mp + d.Mana);
            return true;
        }

        public void Equip(PartyMember m, string slot, string id)
        {
            ItemDef d = Items.Get(id);
            if (d == null) return;
            if (slot == "weapon")
            {
                if (d.Kind != "weapon") return;
                Remove(id, 1);
                if (m.Weapon != null) Add(m.Weapon, 1);
                m.Weapon = id;
            }
            else
            {
                if (d.Kind != "armor") return;
                Remove(id, 1);
                if (m.Armor != null) Add(m.Armor, 1);
                m.Armor = id;
            }
            Clamp(m);
        }

        public void Unequip(PartyMember m, string slot)
        {
            if (slot == "weapon") { if (m.Weapon != null) { Add(m.Weapon, 1); m.Weapon = null; } }
            else { if (m.Armor != null) { Add(m.Armor, 1); m.Armor = null; } }
            Clamp(m);
        }

        public void Socket(PartyMember m, int socket, string id)
        {
            CoreDef d = Cores.Get(id);
            if (d == null) return;
            if (m.Cores[socket] != null) Add(m.Cores[socket], 1);
            Remove(id, 1);
            m.Cores[socket] = id;
            Clamp(m);
        }

        public void Unsocket(PartyMember m, int socket)
        {
            if (m.Cores[socket] == null) return;
            Add(m.Cores[socket], 1);
            m.Cores[socket] = null;
            Clamp(m);
        }

        public void Clamp(PartyMember m)
        {
            m.Hp = Mathf.Clamp(m.Hp, 0, m.MaxHp);
            m.Mp = Mathf.Clamp(m.Mp, 0, m.MaxMp);
        }

        public bool GainXp(int amount)
        {
            bool leveled = false;
            foreach (PartyMember p in Party)
            {
                p.Xp += amount;
                while (p.Xp >= DB.XpToNext(p.Level) && p.Level < 20)
                {
                    p.Xp -= DB.XpToNext(p.Level);
                    p.Level++;
                    p.BaseStr++; p.BaseInt++; p.BaseRes++; p.BaseAgi++;
                    p.Hp = Mathf.Min(p.MaxHp, p.Hp + 12);
                    p.Mp = Mathf.Min(p.MaxMp, p.Mp + 5);
                    leveled = true;
                }
            }
            return leveled;
        }

        public void Save(string slot)
        {
            GameState s = new GameState();
            for (int i = 0; i < Party.Count && i < 3; i++)
            {
                PartyMember p = Party[i];
                s.Levels[i] = p.Level; s.Xp[i] = p.Xp; s.Hp[i] = p.Hp; s.Mp[i] = p.Mp;
                s.Weapon[i] = p.Weapon; s.Armor[i] = p.Armor;
                s.Cores[i] = new string[3] { p.Cores[0], p.Cores[1], p.Cores[2] };
            }
            foreach (ItemStack st in Inventory) s.Inv.Add(new ItemStack(st.Id, st.Count));
            s.Credits = Credits;
            s.Quest = Quest;
            s.Pos = LastPos;
            s.Scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene().name;
            SaveData.Write(slot, s);
        }

        public bool Load(string slot)
        {
            GameState s = SaveData.Read(slot);
            if (s == null) return false;
            for (int i = 0; i < Party.Count && i < 3; i++)
            {
                PartyMember p = Party[i];
                p.Level = s.Levels[i]; p.Xp = s.Xp[i];
                p.Weapon = s.Weapon[i]; p.Armor = s.Armor[i];
                p.Cores = new string[3] { s.Cores[i][0], s.Cores[i][1], s.Cores[i][2] };
                p.Hp = s.Hp[i]; p.Mp = s.Mp[i];
                Clamp(p);
            }
            Inventory.Clear();
            foreach (ItemStack st in s.Inv) Add(st.Id, st.Count);
            Credits = s.Credits;
            Quest = s.Quest;
            LastPos = s.Pos;
            return true;
        }

        public string Objective()
        {
            switch (Quest)
            {
                case QuestStage.Intro: return "Speak to FOREMAN KAIN in Cinder Row.";
                case QuestStage.Accepted: return "Reach SELA VURN at the reactor gate.";
                case QuestStage.Pumps: return "Restart both coolant pumps in the Sump.";
                case QuestStage.Reactor: return "Return to SELA VURN inside Kiln Nine.";
                case QuestStage.Boss: return "Destroy the MARROW-DRIVE KILN WARDEN.";
                default: return "Kiln Nine is stable. Report to FOREMAN KAIN.";
            }
        }
    }
}
