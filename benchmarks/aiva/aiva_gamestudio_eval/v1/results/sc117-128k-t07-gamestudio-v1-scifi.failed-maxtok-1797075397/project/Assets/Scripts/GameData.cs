using UnityEngine;
using System;
using System.Collections.Generic;

// ===== ORIGINAL IP: VULCAN SPUR (industrial sci-fi JRPG vertical slice) =====

public enum SlotType { Weapon, Armor, Core }
public enum AbilityKind { Damage, Heal, Buff, Debuff }

[Serializable]
public class AbilityDef {
    public string id;
    public string name;
    public int mp;
    public int power;
    public AbilityKind kind;
    public string vfx;
}

public static class AbilityDB {
    public static readonly List<AbilityDef> All = new List<AbilityDef>{
        new AbilityDef{ id="arcLash", name="ARC LASH", mp=4, power=26, kind=AbilityKind.Damage, vfx="bolt"},
        new AbilityDef{ id="solderBolt", name="SOLDER BOLT", mp=6, power=44, kind=AbilityKind.Damage, vfx="bolt"},
        new AbilityDef{ id="cinderWhip", name="CINDER WHIP", mp=9, power=70, kind=AbilityKind.Damage, vfx="slash"},
        new AbilityDef{ id="nanoweave", name="NANOWEAVE", mp=7, power=52, kind=AbilityKind.Heal, vfx="heal"},
        new AbilityDef{ id="ironhide", name="IRONHIDE", mp=6, power=8, kind=AbilityKind.Buff, vfx="buff"},
        new AbilityDef{ id="rustStatic", name="RUST STATIC", mp=5, power=14, kind=AbilityKind.Debuff, vfx="bolt"},
    };
    public static AbilityDef Get(string id){ for(int i=0;i<All.Count;i++){ if(All[i].id==id) return All[i]; } return null; }
}

[Serializable]
public class ItemDef {
    public string id;
    public string name;
    public int price;
    public bool consumable;
    public SlotType slot;
    public int atk, def, res, spd;
    public int hp, mp;
    public string grantAbility;
    public bool targetAlly;
    public bool revive;
    public string desc;
}

public static class ItemDB {
    public static readonly List<ItemDef> All = new List<ItemDef>{
        new ItemDef{ id="w_pipe", name="PIPER WRENCH", price=120, slot=SlotType.Weapon, atk=9, desc="Lead pipe with a wrench head."},
        new ItemDef{ id="w_rivetgun", name="RIVET GUN", price=420, slot=SlotType.Weapon, atk=18, res=2, desc="Fires heated rivets. Loud."},
        new ItemDef{ id="w_arcAxe", name="ARC AXE", price=900, slot=SlotType.Weapon, atk=31, spd=-2, desc="Motorised axe, sparks on swing."},
        new ItemDef{ id="w_sawrifle", name="SAW RIFLE", price=1400, slot=SlotType.Weapon, atk=44, res=4, desc="Long teeth, longer recoil."},
        new ItemDef{ id="a_vest", name="OILCAN VEST", price=100, slot=SlotType.Armor, def=6, desc="Stiff, smells of oil."},
        new ItemDef{ id="a_plate", name="SLAG PLATE", price=500, slot=SlotType.Armor, def=15, hp=10, spd=-2, desc="Bolted scrap plate."},
        new ItemDef{ id="a_mesh", name="COOLMESH COAT", price=1100, slot=SlotType.Armor, def=22, res=10, mp=6, desc="Woven heat mesh, glows faint cyan."},
        new ItemDef{ id="c_spark", name="SPARK CORE", price=260, slot=SlotType.Core, grantAbility="arcLash", res=2, desc="Grants ARC LASH."},
        new ItemDef{ id="c_flux", name="FLUX CORE", price=600, slot=SlotType.Core, grantAbility="solderBolt", atk=4, desc="Grants SOLDER BOLT."},
        new ItemDef{ id="c_ember", name="EMBER CORE", price=1200, slot=SlotType.Core, grantAbility="cinderWhip", atk=8, res=4, desc="Grants CINDER WHIP."},
        new ItemDef{ id="c_lattice", name="LATTICE CORE", price=700, slot=SlotType.Core, grantAbility="nanoweave", mp=8, desc="Grants NANOWEAVE."},
        new ItemDef{ id="c_bulwark", name="BULWARK CORE", price=650, slot=SlotType.Core, grantAbility="ironhide", def=8, desc="Grants IRONHIDE."},
        new ItemDef{ id="c_rust", name="RUST CORE", price=300, slot=SlotType.Core, grantAbility="rustStatic", spd=3, desc="Grants RUST STATIC."},
        new ItemDef{ id="i_gel", name="REPAIR GEL", price=60, consumable=true, targetAlly=true, hp=45, desc="Restore 45 HP to one ally."},
        new ItemDef{ id="i_gel2", name="NANO GEL MK2", price=180, consumable=true, targetAlly=true, hp=140, desc="Restore 140 HP to one ally."},
        new ItemDef{ id="i_cell", name="POWER CELL", price=90, consumable=true, targetAlly=true, mp=25, desc="Restore 25 MP to one ally."},
        new ItemDef{ id="i_revive", name="SPARK SPARKER", price=350, consumable=true, targetAlly=true, revive=true, hp=1, desc="Revives a fallen ally on 1 HP."},
    };
    public static ItemDef Get(string id){ for(int i=0;i<All.Count;i++){ if(All[i].id==id) return All[i]; } return null; }
}

[Serializable]
public class HeroDef {
    public string id, name, title;
    public int baseHp, baseMp, baseAtk, baseDef, baseRes, baseSpd;
    public int hpPerLvl, mpPerLvl, atkPerLvl, defPerLvl, resPerLvl, spdPerLvl;
    public Color body, accent;
    public string weaponStyle;
}

public static class HeroDB {
    public static readonly List<HeroDef> All = new List<HeroDef>{
        new HeroDef{ id="vaunt", name="KESSA VAUNT", title="Scrapper",
            baseHp=118, baseMp=32, baseAtk=17, baseDef=14, baseRes=9, baseSpd=11,
            hpPerLvl=22, mpPerLvl=6, atkPerLvl=4, defPerLvl=3, resPerLvl=2, spdPerLvl=2,
            body=new Color(0.86f,0.42f,0.12f), accent=new Color(0.1f,0.9f,0.95f), weaponStyle="wrench"},
        new HeroDef{ id="brann", name="BRANN OKOLE", title="Rig Guard",
            baseHp=164, baseMp=22, baseAtk=20, baseDef=21, baseRes=12, baseSpd=7,
            hpPerLvl=28, mpPerLvl=4, atkPerLvl=5, defPerLvl=4, resPerLvl=3, spdPerLvl=1,
            body=new Color(0.22f,0.26f,0.32f), accent=new Color(1f,0.62f,0.08f), weaponStyle="rifle"},
        new HeroDef{ id="sylt", name="SYLT MARROW", title="Ashrunner",
            baseHp=92, baseMp=64, baseAtk=13, baseDef=10, baseRes=18, baseSpd=14,
            hpPerLvl=16, mpPerLvl=12, atkPerLvl=3, defPerLvl=2, resPerLvl=4, spdPerLvl=3,
            body=new Color(0.55f,0.12f,0.42f), accent=new Color(0.4f,1f,0.55f), weaponStyle="axe"},
    };
    public static HeroDef Get(string id){ for(int i=0;i<All.Count;i++){ if(All[i].id==id) return All[i]; } return null; }
}

[Serializable]
public class EnemyDef {
    public string id, name;
    public int hp, mp, atk, def, res, spd, xp, credits;
    public Color body, accent;
    public float scale;
    public List<string> moves;
    public bool boss;
}

public static class EnemyDB {
    public static readonly List<EnemyDef> All = new List<EnemyDef>{
        new EnemyDef{ id="scrapmite", name="SCRAP MITE", hp=58, mp=0, atk=12, def=6, res=4, spd=8, xp=14, credits=22,
            body=new Color(0.5f,0.44f,0.2f), accent=new Color(0.9f,0.2f,0.2f), scale=0.75f,
            moves=new List<string>{"bite","scrape"} },
        new EnemyDef{ id="husk", name="ASH HUSK", hp=86, mp=14, atk=15, def=8, res=10, spd=9, xp=24, credits=38,
            body=new Color(0.3f,0.32f,0.36f), accent=new Color(0.2f,0.85f,0.9f), scale=1f,
            moves=new List<string>{"claw","rustStatic"} },
        new EnemyDef{ id="warden", name="FURNACE WARDEN", hp=520, mp=90, atk=30, def=17, res=16, spd=12, xp=220, credits=600,
            body=new Color(0.42f,0.14f,0.1f), accent=new Color(1f,0.5f,0.05f), scale=1.7f, boss=true,
            moves=new List<string>{"smash","cinderWhip","ironhide","slam"} },
    };
    public static EnemyDef Get(string id){ for(int i=0;i<All.Count;i++){ if(All[i].id==id) return All[i]; } return null; }
}

[Serializable]
public class MoveDef { public string id, name; public int mp; public int power; public AbilityKind kind; public string vfx; }

public static class MoveDB {
    public static readonly List<MoveDef> All = new List<MoveDef>{
        new MoveDef{ id="bite", name="CRUNCH", mp=0, power=16, kind=AbilityKind.Damage, vfx="slash"},
        new MoveDef{ id="scrape", name="SCRAPE", mp=0, power=12, kind=AbilityKind.Damage, vfx="slash"},
        new MoveDef{ id="claw", name="GAUNT CLAW", mp=4, power=24, kind=AbilityKind.Damage, vfx="slash"},
        new MoveDef{ id="smash", name="PISTON SMASH", mp=8, power=34, kind=AbilityKind.Damage, vfx="slash"},
        new MoveDef{ id="slam", name="SLAG SLAM", mp=18, power=52, kind=AbilityKind.Damage, vfx="bolt"},
        new MoveDef{ id="rustStatic", name="RUST STATIC", mp=5, power=14, kind=AbilityKind.Debuff, vfx="bolt"},
        new MoveDef{ id="ironhide", name="IRONHIDE", mp=6, power=8, kind=AbilityKind.Buff, vfx="buff"},
        new MoveDef{ id="cinderWhip", name="CINDER WHIP", mp=9, power=62, kind=AbilityKind.Damage, vfx="slash"},
    };
    public static MoveDef Get(string id){ for(int i=0;i<All.Count;i++){ if(All[i].id==id) return All[i]; } return null; }
}

// ===== persistent state (JsonUtility friendly: no Dictionary) =====

[Serializable]
public class CharState {
    public string id;
    public int level = 1;
    public int xp = 0;
    public int hp, mp;
    public string weapon = "";
    public string armor = "";
    public string core = "";
}

[Serializable]
public class ItemStack { public string id; public int count; }

[Serializable]
public class SaveData {
    public int version = 4;
    public List<CharState> party = new List<CharState>();
    public List<ItemStack> items = new List<ItemStack>();
    public int credits;
    public int questStage = 0;
    public bool bossDefeated;
    public bool questComplete;
    public float posx, posy, posz;
    public string district;
    public int playTime;
    public float camYaw;
}

public static class GameData {
    public static SaveData Save;
    public const int MaxParty = 3;

    public static void NewGame(){
        Save = new SaveData();
        Save.credits = 180;
        Save.questStage = 0;
        Save.party = new List<CharState>();
        AddHero("vaunt", "w_pipe", "a_vest");
        Add("i_gel", 3);
        Add("i_cell", 1);
        Add("c_spark", 1);
        Add("c_rust", 1);
    }

    public static CharState AddHero(string id, string weapon, string armor){
        var c = new CharState{ id=id, weapon=weapon, armor=armor, core="" };
        Save.party.Add(c);
        c.hp = StatHp(c); c.mp = StatMp(c);
        return c;
    }

    public static int XpToNext(int lvl){ return 40 + lvl * lvl * 26; }

    public static int StatHp(CharState c){
        var h = HeroDB.Get(c.id); if(h==null) return 1;
        int v = h.baseHp + h.hpPerLvl*(c.level-1);
        var a = ItemDB.Get(c.armor); if(a!=null) v += a.hp;
        return Mathf.Max(1,v);
    }
    public static int StatMp(CharState c){
        var h = HeroDB.Get(c.id); if(h==null) return 1;
        int v = h.baseMp + h.mpPerLvl*(c.level-1);
        var a = ItemDB.Get(c.armor); if(a!=null) v += a.mp;
        return Mathf.Max(1,v);
    }
    public static int StatAtk(CharState c){
        var h = HeroDB.Get(c.id); if(h==null) return 1;
        int v = h.baseAtk + h.atkPerLvl*(c.level-1);
        var w = ItemDB.Get(c.weapon); if(w!=null) v += w.atk;
        var co = ItemDB.Get(c.core); if(co!=null) v += co.atk;
        return Mathf.Max(1,v);
    }
    public static int StatDef(CharState c){
        var h = HeroDB.Get(c.id); if(h==null) return 1;
        int v = h.baseDef + h.defPerLvl*(c.level-1);
        var a = ItemDB.Get(c.armor); if(a!=null) v += a.def;
        var co = ItemDB.Get(c.core); if(co!=null) v += co.def;
        return Mathf.Max(1,v);
    }
    public static int StatRes(CharState c){
        var h = HeroDB.Get(c.id); if(h==null) return 1;
        int v = h.baseRes + h.resPerLvl*(c.level-1);
        var w = ItemDB.Get(c.weapon); if(w!=null) v += w.res;
        var a = ItemDB.Get(c.armor); if(a!=null) v += a.res;
        var co = ItemDB.Get(c.core); if(co!=null) v += co.res;
        return Mathf.Max(1,v);
    }
    public static int StatSpd(CharState c){
        var h = HeroDB.Get(c.id); if(h==null) return 1;
        int v = h.baseSpd + h.spdPerLvl*(c.level-1);
        var w = ItemDB.Get(c.weapon); if(w!=null) v += w.spd;
        var co = ItemDB.Get(c.core); if(co!=null) v += co.spd;
        return Mathf.Max(1,v);
    }

    public static List<string> GrantedAbilities(CharState c){
        var list = new List<string>();
        var co = ItemDB.Get(c.core);
        if(co != null && !string.IsNullOrEmpty(co.grantAbility)) list.Add(co.grantAbility);
        return list;
    }

    public static int Count(string id){
        if(Save==null) return 0;
        for(int i=0;i<Save.items.Count;i++){ if(Save.items[i].id==id) return Save.items[i].count; }
        return 0;
    }
    public static void Add(string id, int n){
        if(Save==null) return;
        for(int i=0;i<Save.items.Count;i++){ if(Save.items[i].id==id){ Save.items[i].count += n; return; } }
        Save.items.Add(new ItemStack{ id=id, count=n });
    }
    public static bool Remove(string id, int n){
        if(Count(id) < n) return false;
        for(int i=0;i<Save.items.Count;i++){
            if(Save.items[i].id==id){
                Save.items[i].count -= n;
                if(Save.items[i].count <= 0){ Save.items.RemoveAt(i); }
                return true;
            }
        }
        return false;
    }

    public static void Clamped(){
        if(Save==null) return;
        for(int i=0;i<Save.party.Count;i++){
            var c = Save.party[i];
            c.hp = Mathf.Clamp(c.hp, 0, StatHp(c));
            c.mp = Mathf.Clamp(c.mp, 0, StatMp(c));
        }
    }

    public static string DistrictOf(Vector3 p){
        if(p.x > 4f) return "VULCAN SPUR REACTOR";
        if(p.z < -18f) return "ASH FLATS SLUMS";
        return "KETTLE GLASS DISTRICT";
    }
}
