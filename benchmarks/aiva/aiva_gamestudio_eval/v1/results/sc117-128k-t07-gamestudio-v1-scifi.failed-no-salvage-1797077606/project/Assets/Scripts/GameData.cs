using UnityEngine;
using System.Collections.Generic;

namespace Slagspire
{
    public enum ItemKind { Consumable, Weapon, Armor, Core }
    public enum StatKind { None, Attack, Defense, MaxHP, MaxMP, Speed }

    public class AbilityDef
    {
        public string id;
        public string name;
        public int mp;
        public int power;
        public string kind; // "phys","mag","heal","revive","buff"
        public string desc;
        public AbilityDef(string id,string name,int mp,int power,string kind,string desc)
        { this.id=id; this.name=name; this.mp=mp; this.power=power; this.kind=kind; this.desc=desc; }
    }

    public class CoreDef
    {
        public string id; public string name; public string desc;
        public string abilityId; public StatKind stat; public int statValue;
        public CoreDef(string id,string name,string desc,string abilityId,StatKind stat,int statValue)
        { this.id=id; this.name=name; this.desc=desc; this.abilityId=abilityId; this.stat=stat; this.statValue=statValue; }
    }

    public class ItemDef
    {
        public string id; public string name; public ItemKind kind; public int price;
        public string desc; public int atk; public int def; public int healHP; public int healMP;
        public string abilityId; public StatKind stat; public int statValue; public int power;
        public bool battleUsable;
        public static ItemDef Make(string id,string name,ItemKind kind,int price,string desc,int atk,int def,int healHP,int healMP,string abilityId,StatKind stat,int statValue,int power,bool battleUsable)
        {
            ItemDef d = new ItemDef();
            d.id=id; d.name=name; d.kind=kind; d.price=price; d.desc=desc;
            d.atk=atk; d.def=def; d.healHP=healHP; d.healMP=healMP; d.abilityId=abilityId;
            d.stat=stat; d.statValue=statValue; d.power=power; d.battleUsable=battleUsable;
            return d;
        }
    }

    public class HeroDef
    {
        public string id; public string name; public string title; public Color col;
        public int baseHP, baseMP, baseAtk, baseDef, baseSpd;
        public string[] abilityIds;
        public HeroDef(string id,string name,string title,Color col,int hp,int mp,int atk,int def,int spd,string[] ab)
        { this.id=id; this.name=name; this.title=title; this.col=col; baseHP=hp; baseMP=mp; baseAtk=atk; baseDef=def; baseSpd=spd; abilityIds=ab; }
    }

    public class EnemyDef
    {
        public string id; public string name; public int hp; public int mp; public int atk; public int def; public int spd;
        public int xp; public int credits; public Color col; public string[] abilityIds; public bool boss;
        public EnemyDef(string id,string name,int hp,int mp,int atk,int def,int spd,int xp,int credits,Color col,string[] ab,bool boss)
        { this.id=id; this.name=name; this.hp=hp; this.mp=mp; this.atk=atk; this.def=def; this.spd=spd; this.xp=xp; this.credits=credits; this.col=col; this.abilityIds=ab; this.boss=boss; }
    }

    public static class GameDB
    {
        public static Dictionary<string,HeroDef> Heroes = new Dictionary<string,HeroDef>();
        public static Dictionary<string,EnemyDef> Enemies = new Dictionary<string,EnemyDef>();
        public static Dictionary<string,ItemDef> Items = new Dictionary<string,ItemDef>();
        public static Dictionary<string,AbilityDef> Abilities = new Dictionary<string,AbilityDef>();
        public static Dictionary<string,CoreDef> Cores = new Dictionary<string,CoreDef>();

        static GameDB()
        {
            // ---- Abilities ----
            AddAb(new AbilityDef("strike","Rivet Slam",0,14,"phys","Heavy blow with the cannon stock."));
            AddAb(new AbilityDef("arc","Arc Lance",6,26,"mag","Piercing arc of charged light."));
            AddAb(new AbilityDef("mend","Mend Field",7,34,"heal","Knit flesh with restorative light."));
            AddAb(new AbilityDef("volley","Scrap Volley",5,18,"mag","Spray of shrapnel, hits all foes."));
            AddAb(new AbilityDef("guard_up","Bulwark",6,0,"buff","Raise defence for the whole party."));
            AddAb(new AbilityDef("spark","Static Lash",4,22,"mag","Jolt a single foe with live current."));
            AddAb(new AbilityDef("revive","Rekindle",12,50,"revive","Bring a fallen ally back to their feet."));
            AddAb(new AbilityDef("quake","Piston Quake",10,32,"phys","Ground-shaking slam, hits all foes."));
            AddAb(new AbilityDef("swift","Overdrive",8,0,"buff","Raise speed and attack for the party."));

            // ---- Heroes ----
            Heroes["kray"] = new HeroDef("kray","Sable Kray","Riveteer", new Color(0.95f,0.55f,0.15f),78,20,17,14,9,new string[]{"strike","guard_up","quake"});
            Heroes["nyx"] = new HeroDef("nyx","Nyx Ardel","Arc-Weaver", new Color(0.25f,0.85f,0.95f),58,46,11,9,12,new string[]{"arc","mend","volley"});
            Heroes["brisk"] = new HeroDef("brisk","Brisk Vell","Skirmisher", new Color(0.95f,0.30f,0.75f),62,28,14,10,18,new string[]{"spark","swift","revive"});

            // ---- Enemies ----
            Enemies["crawler"] = new EnemyDef("crawler","Slag Crawler",46,0,12,8,11,18,26,new Color(0.55f,0.45f,0.35f),new string[]{"strike"},false);
            Enemies["thrall"] = new EnemyDef("thrall","Rust Thrall",62,14,15,10,8,26,34,new Color(0.70f,0.35f,0.25f),new string[]{"strike","spark"},false);
            Enemies["warden"] = new EnemyDef("warden","Flux Warden Cortex",320,80,24,16,14,140,220,new Color(0.40f,0.95f,0.75f),new string[]{"arc","volley","quake","mend"},true);

            // ---- Facet Cores ----
            AddCore(new CoreDef("core_arc","Arc Facet","Grants Arc Lance when socketed.","arc",StatKind.None,0));
            AddCore(new CoreDef("core_mend","Mend Facet","Grants Mend Field when socketed.","mend",StatKind.None,0));
            AddCore(new CoreDef("core_quake","Piston Facet","Grants Piston Quake when socketed.","quake",StatKind.None,0));
            AddCore(new CoreDef("core_plate","Ballast Plate","+6 Defence while socketed.",null,StatKind.Defense,6));
            AddCore(new CoreDef("core_cell","Capacitor Cell","+14 Max MP while socketed.",null,StatKind.MaxMP,14));
            AddCore(new CoreDef("core_edge","Edge Filament","+7 Attack while socketed.",null,StatKind.Attack,7));
            AddCore(new CoreDef("core_spring","Spring Coil","+4 Speed while socketed.",null,StatKind.Speed,4));
            AddCore(new CoreDef("core_revive","Kindled Facet","Grants Rekindle when socketed.","revive",StatKind.None,0));

            // ---- Items ----
            AddItem(ItemDef.Make("potion","Coolant Vial",ItemKind.Consumable,40,"Restores 45 HP.",0,0,45,0,null,StatKind.None,0,0,true));
            AddItem(ItemDef.Make("ether","Arc Battery",ItemKind.Consumable,60,"Restores 22 MP.",0,0,0,22,null,StatKind.None,0,0,true));
            AddItem(ItemDef.Make("elixir","Flux Solvent",ItemKind.Consumable,180,"Restores 90 HP and 40 MP.",0,0,90,40,null,StatKind.None,0,0,true));
            AddItem(ItemDef.Make("revive","Rekindle Patch",ItemKind.Consumable,120,"Revives a fallen ally with 40 HP.",0,0,40,0,"revive",StatKind.None,0,0,true));

            AddItem(ItemDef.Make("w_kray","Rivet Cannon",ItemKind.Weapon,0,"Heavy bore. Atk +9.",9,0,0,0,null,StatKind.None,0,0,false));
            AddItem(ItemDef.Make("w_nyx","Arc Rod",ItemKind.Weapon,0,"Focus rod. Atk +6, MP +8.",6,0,0,0,null,StatKind.MaxMP,8,0,false));
            AddItem(ItemDef.Make("w_brisk","Twin Shives",ItemKind.Weapon,0,"Paired blades. Atk +7, Spd +3.",7,0,0,0,null,StatKind.Speed,3,0,false));
            AddItem(ItemDef.Make("w_scrap","Scrap Cleaver",ItemKind.Weapon,260,"Salvaged heavy blade. Atk +14.",14,0,0,0,null,StatKind.None,0,0,false));

            AddItem(ItemDef.Make("a_kray","Hazard Plate",ItemKind.Armor,0,"Studded plate. Def +7.",0,7,0,0,null,StatKind.None,0,0,false));
            AddItem(ItemDef.Make("a_nyx","Weave Coat",ItemKind.Armor,0,"Conductive weave. Def +4, MP +10.",0,4,0,0,null,StatKind.MaxMP,10,0,false));
            AddItem(ItemDef.Make("a_brisk","Slip Rig",ItemKind.Armor,0,"Light rig. Def +5, Spd +3.",0,5,0,0,null,StatKind.Speed,3,0,false));
            AddItem(ItemDef.Make("a_plate","Bulk Plate",ItemKind.Armor,300,"Reinforced plating. Def +12.",0,12,0,0,null,StatKind.None,0,0,false));

            foreach (string id in new string[]{"core_arc","core_mend","core_quake","core_plate","core_cell","core_edge","core_spring","core_revive"})
                if (Items.ContainsKey(id)) Items[id].kind = ItemKind.Core;
        }

        static void AddAb(AbilityDef a){ Abilities[a.id]=a; }
        static void AddCore(CoreDef c){ Cores[c.id]=c; }
        static void AddItem(ItemDef i){ Items[i.id]=i; }

        public static HeroDef Hero(string id){ return Heroes[id]; }
        public static EnemyDef Foe(string id){ return Enemies[id]; }
        public static ItemDef Item(string id){ ItemDef d; Items.TryGetValue(id,out d); return d; }
        public static AbilityDef Ab(string id){ AbilityDef a; Abilities.TryGetValue(id,out a); return a; }
        public static CoreDef Core(string id){ CoreDef c; Cores.TryGetValue(id,out c); return c; }

        public static int XpForLevel(int lvl){ return 40 + (lvl-1)*55; }
    }
}
