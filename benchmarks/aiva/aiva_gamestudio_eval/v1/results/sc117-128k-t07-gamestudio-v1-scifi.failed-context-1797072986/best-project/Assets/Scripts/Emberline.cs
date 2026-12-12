using System;
using System.Collections.Generic;
using UnityEngine;

namespace Emberline
{
    public enum QuestStage { Intro, Accepted, Pumps, Reactor, Boss, Complete }

    public static class DB
    {
        public static readonly string[] HeroNames = { "ROOK SALVAINE", "NIM ASHVARE", "BEX KARRO" };
        public static readonly string[] HeroRoles = { "BREAKER", "FLUXWRIGHT", "SCRAP-RUNNER" };
        public static readonly Color[] HeroColor = { new Color(0.95f, 0.52f, 0.10f), new Color(0.15f, 0.85f, 0.90f), new Color(0.95f, 0.25f, 0.55f) };
        public static int HpFor(int l) { return 42 + l * 12; }
        public static int MpFor(int l) { return 16 + l * 5; }
        public static int StrFor(int l) { return 9 + l * 2; }
        public static int IntFor(int l) { return 9 + l * 2; }
        public static int ResFor(int l) { return 6 + l * 2; }
        public static int AgiFor(int l) { return 7 + l * 2; }
        public static int XpToNext(int l) { return 40 + l * 45; }
    }

    public static class G
    {
        public static Game I;
        public static int Rnd(int n) { return UnityEngine.Random.Range(0, n); }
        public static float Rng(float a, float b) { return UnityEngine.Random.Range(a, b); }
    }

    public class PartyMember
    {
        public int Id;
        public int Level = 1;
        public int Xp = 0;
        public int Hp, Mp;
        public int BaseStr, BaseInt, BaseRes, BaseAgi;
        public string Weapon;
        public string Armor;
        public string[] Cores = new string[3] { null, null, null };
        public bool Alive { get { return Hp > 0; } }

        public int MaxHp { get { return DB.HpFor(Level) + Bonus("Hp"); } }
        public int MaxMp { get { return DB.MpFor(Level) + Bonus("Mp"); } }
        public int Str { get { return BaseStr + Bonus("Str"); } }
        public int Int { get { return BaseInt + Bonus("Int"); } }
        public int Res { get { return BaseRes + Bonus("Res"); } }
        public int Agi { get { return BaseAgi + Bonus("Agi"); } }

        public int Bonus(string stat)
        {
            int b = 0;
            string[] parts = new string[2] { Weapon, Armor };
            for (int i = 0; i < 2; i++)
            {
                ItemDef it = Items.Get(parts[i]);
                if (it == null || it.Stat == null) continue;
                for (int k = 0; k < it.Stat.Length; k += 2)
                    if (it.Stat[k] == stat) b += it.Stat[k + 1];
            }
            foreach (string c in Cores)
            {
                CoreDef cd = Cores.Get(c);
                if (cd.Stat == null) continue;
                for (int k = 0; k < cd.Stat.Length; k += 2)
                    if (cd.Stat[k] == stat) b += cd.Stat[k + 1];
            }
            return b;
        }

        public List<string> Abilities()
        {
            List<string> list = new List<string>();
            string[] parts = new string[2] { Weapon, Armor };
            for (int i = 0; i < 2; i++)
            {
                ItemDef it = Items.Get(parts[i]);
                if (it != null && it.Grants != null && !list.Contains(it.Grants)) list.Add(it.Grants);
            }
            foreach (string c in Cores)
            {
                CoreDef cd = Cores.Get(c);
                if (cd.Ability != null && !list.Contains(cd.Ability)) list.Add(cd.Ability);
            }
            if (list.Count == 0) list.Add(null);
            return list;
        }
    }

    public class ItemStack
    {
        public string Id;
        public int Count;
        public ItemStack(string id, int count) { Id = id; Count = count; }
    }

    public class ItemDef
    {
        public string Id, Name, Desc, Kind, Grants;
        public int Price, Heal, Mana;
        public int[] Stat;
        public ItemDef(string id, string name, string kind, string desc, int price, int heal, int mana, string grants, int[] stat)
        {
            Id = id; Name = name; Kind = kind; Desc = desc; Price = price; Heal = heal; Mana = mana; Grants = grants; Stat = stat;
        }
    }

    public class CoreDef
    {
        public string Id, Name, Desc, Ability, Stat;
        public Color Color;
        public CoreDef(string id, string name, string ability, string stat, string desc, Color color)
        {
            Id = id; Name = name; Ability = ability; Stat = stat; Desc = desc; Color = color;
        }
    }

    public class AbilityDef
    {
        public string Id, Name, Desc;
        public int Cost, Power, Hits;
        public bool Heal, Attack, Aoe;
        public int BuffStat, BuffAmt, BuffTurns;
        public Color Color;
        public AbilityDef(string id, string name, int cost, int power, bool heal, bool attack, int hits, bool aoe, int buffStat, int buffAmt, int buffTurns, string desc, Color color)
        {
            Id = id; Name = name; Desc = desc; Cost = cost; Power = power; Heal = heal; Attack = attack; Hits = hits; Aoe = aoe; BuffStat = buffStat; BuffAmt = buffAmt; BuffTurns = buffTurns; Color = color;
        }
    }

    public class EnemyDef
    {
        public string Id, Name;
        public int Hp, Mp, Str, Int, Res, Agi;
        public int Xp, Credits;
        public Color Color, Glow;
        public bool Boss;
        public int Scale;
        public EnemyDef(string id, string name, int hp, int mp, int str, int intel, int res, int agi, int xp, int credits, Color color, Color glow, bool boss, int scale)
        {
            Id = id; Name = name; Hp = hp; Mp = mp; Str = str; Int = intel; Res = res; Agi = agi; Xp = xp; Credits = credits; Color = color; Glow = glow; Boss = boss; Scale = scale;
        }
    }

    public class NpcDef
    {
        public string Id, Name, Title, Color;
        public Vector3 Pos;
        public float R;
        public NpcDef(string id, string name, string title, string color, float x, float z, float r)
        {
            Id = id; Name = name; Title = title; Color = color; Pos = new Vector3(x, 0f, z); R = r;
        }
    }

    public static class Items
    {
        public static readonly List<ItemDef> All = new List<ItemDef>();
        static readonly Dictionary<string, ItemDef> Map = new Dictionary<string, ItemDef>();
        static void Add(ItemDef d) { All.Add(d); Map[d.Id] = d; }
        public static ItemDef Get(string id)
        {
            ItemDef d;
            if (id != null && Map.TryGetValue(id, out d)) return d;
            return null;
        }
        static int[] S(params int[] p) { return p; }
        static Items()
        {
            Add(new ItemDef("gel", "Repair Gel", "consumable", "Seals plating and knits flesh. Restores 45 HP.", 60, 45, 0, null, null));
            Add(new ItemDef("cell", "Flux Cell", "consumable", "A cracked capacitor. Restores 20 MP.", 80, 0, 20, null, null));
            Add(new ItemDef("tonic", "Ash Tonic", "consumable", "Bitter sump brew. Restores 110 HP to one ally.", 150, 110, 0, null, null));
            Add(new ItemDef("stim", "Combat Stim", "consumable", "Raises Strength by 6 for the rest of a battle.", 120, 0, 0, null, null));
            Add(new ItemDef("ether", "Kiln Ether", "consumable", "Superheated condensate. Restores 60 MP to one ally.", 220, 0, 60, null, null));
            Add(new ItemDef("w_breaker", "Gristbreaker", "weapon", "Rook. A pile driver with a demolition head.", 400, 0, 0, null, S("Str", 8, "Res", 2)));
            Add(new ItemDef("w_coil", "Arc Coil Staff", "weapon", "Nim. A flux lance that hums at 400 hertz.", 420, 0, 0, "arc_lance", S("Int", 9)));
            Add(new ItemDef("w_cleaver", "Sump Cleaver", "weapon", "Bex. Oversized cutting blade, badly sharpened.", 380, 0, 0, null, S("Str", 5, "Agi", 5)));
            Add(new ItemDef("w_rail", "Combine Railpick", "weapon", "Combine issue. Heavier, and the flux coil is tuned.", 700, 0, 0, "arc_lance", S("Str", 6, "Int", 6)));
            Add(new ItemDef("a_rig", "Stack Rig", "armor", "Rook. Layered plate, hazard orange, vents steam.", 350, 0, 0, null, S("Res", 7, "Hp", 20)));
            Add(new ItemDef("a_coat", "Halo Coat", "armor", "Nim. Insulated coat with glowing seam trim.", 350, 0, 0, null, S("Res", 4, "Mp", 16)));
            Add(new ItemDef("a_run", "Runner Harness", "armor", "Bex. Straps, grapple rig, scrap plate.", 320, 0, 0, null, S("Res", 5, "Agi", 6)));
            Add(new ItemDef("a_plate", "Foundry Plate", "armor", "Heavy Combine plating. Slows you down, saves your life.", 760, 0, 0, null, S("Res", 12, "Hp", 45, "Agi", -3)));
        }
    }

    public static class Cores
    {
        public static readonly List<CoreDef> All = new List<CoreDef>();
        static readonly Dictionary<string, CoreDef> Map = new Dictionary<string, CoreDef>();
        static void Add(CoreDef d) { All.Add(d); Map[d.Id] = d; }
        public static CoreDef Get(string id)
        {
            CoreDef d;
            if (id != null && Map.TryGetValue(id, out d)) return d;
            return null;
        }
        static int[] S(params int[] p) { return p; }
        static Cores()
        {
            Add(new CoreDef("core_arc", "ARC CORE", "arc_lance", null, "Grants ARC LANCE. A spear of stacked current.", new Color(0.35f, 0.95f, 1.00f)));
            Add(new CoreDef("core_sear", "SEAR CORE", "sear_wave", null, "Grants SEAR WAVE. Burns every enemy at once.", new Color(1.00f, 0.45f, 0.10f)));
            Add(new CoreDef("core_mend", "MEND CORE", "mend_pulse", null, "Grants MEND PULSE. Knits one ally plate and flesh.", new Color(0.45f, 1.00f, 0.55f)));
            Add(new CoreDef("core_rift", "RIFT CORE", null, "Int", "Passive. +7 Intellect while socketed.", new Color(0.75f, 0.45f, 1.00f)));
            Add(new CoreDef("core_plate", "BULWARK CORE", null, "Res", "Passive. +8 Resolve while socketed.", new Color(0.85f, 0.85f, 0.90f)));
            Add(new CoreDef("core_surge", "SURGE CORE", null, "Str", "Passive. +7 Strength while socketed.", new Color(1.00f, 0.80f, 0.20f)));
        }
    }

    public static class Abilities
    {
        public static readonly List<AbilityDef> All = new List<AbilityDef>();
        static readonly Dictionary<string, AbilityDef> Map = new Dictionary<string, AbilityDef>();
        static void Add(AbilityDef d) { All.Add(d); Map[d.Id] = d; }
        public static AbilityDef Get(string id)
        {
            AbilityDef d;
            if (id != null && Map.TryGetValue(id, out d)) return d;
            return null;
        }
        static Abilities()
        {
            Add(new AbilityDef("arc_lance", "ARC LANCE", 6, 26, false, true, 1, false, 0, 0, 0, "A stacked-current spear. Heavy single-target flux damage.", new Color(0.35f, 0.95f, 1.00f)));
            Add(new AbilityDef("sear_wave", "SEAR WAVE", 11, 19, false, true, 1, true, 0, 0, 0, "A vented heat cone. Hits every enemy.", new Color(1.00f, 0.45f, 0.10f)));
            Add(new AbilityDef("mend_pulse", "MEND PULSE", 7, 40, true, false, 1, false, 0, 0, 0, "Emergency suture field. Restores HP to one ally.", new Color(0.45f, 1.00f, 0.55f)));
            Add(new AbilityDef("grind", "GRIND", 9, 44, false, true, 1, false, 0, 0, 0, "A full pile-driver swing. Massive damage to one target.", new Color(1.00f, 0.62f, 0.15f)));
            Add(new AbilityDef("flux_burst", "FLUX BURST", 12, 20, false, true, 2, false, 0, 0, 0, "Overload the coil. Two hits at moderate power.", new Color(0.75f, 0.45f, 1.00f)));
            Add(new AbilityDef("plate_up", "PLATE UP", 6, 0, false, false, 1, false, "Res", 8, 3, "Brace servos. Raises Resolve for three turns.", new Color(0.85f, 0.85f, 0.90f)));
            Add(new AbilityDef("surge_up", "SURGE UP", 6, 0, false, false, 1, false, "Str", 8, 3, "Inject stimulant. Raises Strength for three turns.", new Color(1.00f, 0.80f, 0.20f)));
        }
    }

    public static class Enemies
    {
        public static readonly List<EnemyDef> All = new List<EnemyDef>();
        static void Add(EnemyDef d) { All.Add(d); }
        static Enemies()
        {
            Add(new EnemyDef("hound", "SLAG HOUND", 78, 0, 13, 4, 6, 11, 34, 45, new Color(0.42f, 0.30f, 0.24f), new Color(1.00f, 0.35f, 0.10f), false, 10));
            Add(new EnemyDef("enforcer", "COMBINE ENFORCER", 110, 20, 15, 12, 12, 8, 52, 70, new Color(0.55f, 0.58f, 0.62f), new Color(0.30f, 0.85f, 1.00f), false, 12));
            Add(new EnemyDef("crawler", "SUMP CRAWLER", 62, 0, 11, 3, 4, 14, 28, 38, new Color(0.30f, 0.38f, 0.28f), new Color(0.60f, 1.00f, 0.35f), false, 9));
            Add(new EnemyDef("warden", "MARROW-DRIVE KILN WARDEN", 520, 90, 24, 22, 18, 10, 300, 400, new Color(0.38f, 0.34f, 0.30f), new Color(1.00f, 0.42f, 0.08f), true, 22));
        }
    }

    public static class Npcs
    {
        public static readonly List<NpcDef> All = new List<NpcDef>();
        static void Add(string id, string name, string title, string color, float x, float z, float r)
        {
            All.Add(new NpcDef(id, name, title, color, x, z, r));
        }
        public static NpcDef ById(string id)
        {
            foreach (NpcDef n in All) if (n.Id == id) return n;
            return null;
        }
        static Npcs()
        {
            Add("foreman", "FOREMAN DOLTH KAIN", "Cinder Row Works Council", "#ffb347", -2f, 1f, 1.6f);
            Add("broker", "MIRA OKONJO", "Scrap Broker, OKONJO EXCHANGE", "#7cf7c8", -22f, 1f, 1.6f);
            Add("keeper", "POD KEEPER VESS", "Rest Pod, THE EMBERLINE", "#ff6fa5", 22f, 1f, 1.6f);
            Add("sela", "SELA VURN", "Salvager, missing near Kiln Nine", "#ffd166", 0f, 46f, 2.0f);
            Add("urchin", "PIG-WATT", "Sump scavenger", "#9ad86b", 14f, 40f, 1.6f);
            Add("watcher", "SCRAP-JACK", "Combine watchman", "#8fd6ff", -30f, 30f, 1.6f);
        }
    }
}
