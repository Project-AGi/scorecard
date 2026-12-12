using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using UnityEngine;

namespace Emberline
{
    public static class SaveData
    {
        public const string Magic = "EMBERLINE1";

        public static string Path(string slot)
        {
            return System.IO.Path.Combine(Application.persistentDataPath, "emberline_" + slot + ".esv");
        }

        public static void Write(string slot, GameState s)
        {
            StringBuilder b = new StringBuilder();
            b.Append(Magic).Append('\n');
            b.Append("V=1").Append('\n');
            b.Append("CREDITS=").Append(s.Credits).Append('\n');
            b.Append("QUEST=").Append((int)s.Quest).Append('\n');
            b.Append("SCENE=").Append(s.Scene ?? "world").Append('\n');
            b.Append("POS=").Append(s.Pos.x.ToString("R", CultureInfo.InvariantCulture)).Append(',')
             .Append(s.Pos.y.ToString("R", CultureInfo.InvariantCulture)).Append(',')
             .Append(s.Pos.z.ToString("R", CultureInfo.InvariantCulture)).Append('\n');
            for (int i = 0; i < 3; i++)
            {
                b.Append('H').Append(i).Append('=')
                 .Append(s.Levels[i]).Append(',').Append(s.Xp[i]).Append(',')
                 .Append(s.Hp[i]).Append(',').Append(s.Mp[i]).Append(',')
                 .Append(s.Weapon[i] ?? "-").Append(',')
                 .Append(s.Armor[i] ?? "-").Append(',')
                 .Append(s.Cores[i][0] ?? "-").Append(',')
                 .Append(s.Cores[i][1] ?? "-").Append(',')
                 .Append(s.Cores[i][2] ?? "-").Append('\n');
            }
            foreach (ItemStack st in s.Inv)
                b.Append("I=").Append(st.Id).Append(',').Append(st.Count).Append('\n');
            try
            {
                System.IO.File.WriteAllText(Path(slot), b.ToString());
            }
            catch (Exception e)
            {
                Debug.Log("Save failed: " + e.Message);
            }
        }

        public static GameState Read(string slot)
        {
            string text;
            try
            {
                if (!System.IO.File.Exists(Path(slot))) return null;
                text = System.IO.File.ReadAllText(Path(slot));
            }
            catch (Exception e)
            {
                Debug.Log("Load failed: " + e.Message);
                return null;
            }
            if (string.IsNullOrEmpty(text)) return null;

            GameState s = new GameState();
            s.Cores[0] = new string[3] { null, null, null };
            s.Cores[1] = new string[3] { null, null, null };
            s.Cores[2] = new string[3] { null, null, null };
            s.Inv = new List<ItemStack>();
            s.Pos = Vector3.zero;
            s.Quest = QuestStage.Intro;
            s.Scene = "world";

            string[] lines = text.Split('\n');
            foreach (string raw in lines)
            {
                string line = raw.Trim();
                if (line.Length == 0) continue;
                int eq = line.IndexOf('=');
                if (eq < 0) continue;
                string key = line.Substring(0, eq);
                string[] v = line.Substring(eq + 1).Split(',');
                switch (key)
                {
                    case "V":
                        break;
                    case "CREDITS":
                        int c;
                        if (int.TryParse(v[0], out c)) s.Credits = c;
                        break;
                    case "QUEST":
                        int q;
                        if (int.TryParse(v[0], out q)) s.Quest = (QuestStage)q;
                        break;
                    case "SCENE":
                        s.Scene = v[0];
                        break;
                    case "POS":
                        float x, y, z;
                        if (v.Length > 2
                            && float.TryParse(v[0], NumberStyles.Float, CultureInfo.InvariantCulture, out x)
                            && float.TryParse(v[1], NumberStyles.Float, CultureInfo.InvariantCulture, out y)
                            && float.TryParse(v[2], NumberStyles.Float, CultureInfo.InvariantCulture, out z))
                            s.Pos = new Vector3(x, y, z);
                        break;
                    case "H0":
                    case "H1":
                    case "H2":
                        int idx = key == "H0" ? 0 : (key == "H1" ? 1 : 2);
                        if (v.Length > 8)
                        {
                            s.Levels[idx] = ParseInt(v[0], 1);
                            s.Xp[idx] = ParseInt(v[1], 0);
                            s.Hp[idx] = ParseInt(v[2], 40);
                            s.Mp[idx] = ParseInt(v[3], 10);
                            s.Weapon[idx] = Null(v[4]);
                            s.Armor[idx] = Null(v[5]);
                            s.Cores[idx][0] = Null(v[6]);
                            s.Cores[idx][1] = v.Length > 7 ? Null(v[7]) : null;
                            s.Cores[idx][2] = v.Length > 8 ? Null(v[8]) : null;
                        }
                        break;
                    case "I":
                        if (v.Length > 1) s.Inv.Add(new ItemStack(v[0], ParseInt(v[1], 1)));
                        break;
                }
            }
            return s;
        }

        public static bool RoundTrip(string slot)
        {
            GameState a = new GameState();
            a.Cores[0] = new string[3] { null, null, null };
            a.Cores[1] = new string[3] { null, null, null };
            a.Cores[2] = new string[3] { null, null, null };
            a.Inv = new List<ItemStack>();
            a.Credits = 777;
            a.Quest = QuestStage.Pumps;
            a.Scene = "world";
            a.Pos = new Vector3(1.5f, 0f, -12.25f);
            a.Levels[0] = 4; a.Xp[0] = 33; a.Hp[0] = 61; a.Mp[0] = 17;
            a.Weapon[0] = "w_rail"; a.Armor[0] = "a_plate";
            a.Cores[0][0] = "core_arc"; a.Cores[0][1] = "core_sear"; a.Cores[0][2] = null;
            a.Levels[1] = 3; a.Xp[1] = 12; a.Hp[1] = 40; a.Mp[1] = 22;
            a.Weapon[1] = "w_coil"; a.Armor[1] = "a_coat";
            a.Cores[1][0] = "core_rift";
            a.Levels[2] = 2; a.Xp[2] = 5; a.Hp[2] = 30; a.Mp[2] = 14;
            a.Weapon[2] = "w_cleaver"; a.Armor[2] = "a_run";
            a.Cores[2][1] = "core_plate";
            a.Inv.Add(new ItemStack("gel", 3));
            a.Inv.Add(new ItemStack("core_mend", 1));

            Write(slot, a);
            GameState b = Read(slot);
            if (b == null) return false;

            if (b.Credits != a.Credits) return false;
            if (b.Quest != a.Quest) return false;
            if (b.Scene != a.Scene) return false;
            if (!Near(b.Pos, a.Pos)) return false;
            for (int i = 0; i < 3; i++)
            {
                if (b.Levels[i] != a.Levels[i]) return false;
                if (b.Xp[i] != a.Xp[i]) return false;
                if (b.Hp[i] != a.Hp[i]) return false;
                if (b.Mp[i] != a.Mp[i]) return false;
                if (b.Weapon[i] != a.Weapon[i]) return false;
                if (b.Armor[i] != a.Armor[i]) return false;
                for (int k = 0; k < 3; k++)
                    if (b.Cores[i][k] != a.Cores[i][k]) return false;
            }
            if (b.Inv.Count != a.Inv.Count) return false;
            for (int i = 0; i < a.Inv.Count; i++)
                if (b.Inv[i].Id != a.Inv[i].Id || b.Inv[i].Count != a.Inv[i].Count) return false;
            return true;
        }

        static bool Near(Vector3 a, Vector3 b)
        {
            return Mathf.Abs(a.x - b.x) < 0.001f && Mathf.Abs(a.y - b.y) < 0.001f && Mathf.Abs(a.z - b.z) < 0.001f;
        }

        static string Null(string s)
        {
            if (s == null || s == "-" || s.Length == 0) return null;
            return s;
        }

        static int ParseInt(string s, int def)
        {
            int n;
            return int.TryParse(s, out n) ? n : def;
        }
    }
}
