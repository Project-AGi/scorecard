using System;
using UnityEngine;

namespace Emberline
{
    public static class ProcTex
    {
        static Texture2D _noise, _scan, _frame, _glow, _grid;

        public static Texture2D Noise()
        {
            if (_noise != null) return _noise;
            _noise = Make(256, 256, delegate(int x, int y)
            {
                float v = Mathf.PerlinNoise(x * 0.06f, y * 0.06f) * 0.65f + Mathf.PerlinNoise(x * 0.22f, y * 0.22f) * 0.35f;
                return new Color(v, v, v, 1f);
            }, true, true);
            _noise.name = "proc_noise";
            return _noise;
        }

        public static Texture2D Scan()
        {
            if (_scan != null) return _scan;
            _scan = Make(8, 8, delegate(int x, int y)
            {
                return (y % 4 < 2) ? new Color(1f, 1f, 1f, 1f) : new Color(0.60f, 0.60f, 0.60f, 1f);
            }, false, true);
            _scan.name = "proc_scan";
            return _scan;
        }

        public static Texture2D Grid()
        {
            if (_grid != null) return _grid;
            _grid = Make(256, 256, delegate(int x, int y)
            {
                bool line = (x % 32 < 1) || (y % 32 < 1) || (x % 128 < 2) || (y % 128 < 2);
                float g = line ? 0.85f : 0.32f;
                return new Color(g, g, g, 1f);
            }, true, true);
            _grid.name = "proc_grid";
            return _grid;
        }

        public static Texture2D Frame()
        {
            if (_frame != null) return _frame;
            _frame = Make(64, 64, delegate(int x, int y)
            {
                bool border = x < 3f || y < 3f || x > 60f || y > 60f;
                bool inner = x > 4f && y > 4f && x < 59f && y < 59f;
                if (border) return new Color(0.42f, 0.44f, 0.48f, 1f);
                if (inner) return new Color(0.10f, 0.11f, 0.13f, 1f);
                return new Color(0.22f, 0.23f, 0.26f, 1f);
            }, false, false);
            _frame.name = "proc_frame";
            return _frame;
        }

        public static Texture2D Glow()
        {
            if (_glow != null) return _glow;
            _glow = Make(64, 64, delegate(int x, int y)
            {
                float dx = (x - 31.5f) / 31.5f;
                float dy = (y - 31.5f) / 31.5f;
                float d = Mathf.Sqrt(dx * dx + dy * dy);
                float a = Mathf.Clamp(1f - d, 0f, 1f);
                a = a * a;
                return new Color(1f, 1f, 1f, a);
            }, false, false);
            _glow.name = "proc_glow";
            return _glow;
        }

        public static Texture2D Make(int w, int h, Func<int, int, Color> fn, bool linear, bool wrap)
        {
            Texture2D t = new Texture2D(w, h, TextureFormat.RGBA32, false);
            Color[] px = new Color[w * h];
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++)
                    px[y * w + x] = fn(x, y);
            t.SetPixels(px);
            t.Apply(false, true);
            t.wrapMode = wrap ? TextureWrapMode.Repeat : TextureWrapMode.Clamp;
            t.filterMode = FilterMode.Bilinear;
            if (linear) t.anisoLevel = 4;
            return t;
        }

        public static Material Mat(string name, Color col, float metallic, float smooth, Color emissive, float emissiveStrength)
        {
            Material m = new Material(Shader.Find("Standard"));
            m.name = name;
            m.color = col;
            m.SetFloat("_Metallic", metallic);
            m.SetFloat("_Glossiness", smooth);
            if (emissive.a > 0f)
            {
                m.EnableKeyword("_EMISSION");
                m.SetColor("_EmissionColor", new Color(emissive.r, emissive.g, emissive.b, 1f) * emissiveStrength);
            }
            return m;
        }

        public static Material Textured(string name, Color col, float metallic, float smooth, Texture tex, Vector2 tiling)
        {
            Material m = Mat(name, col, metallic, smooth, Color.black, 0f);
            m.mainTexture = tex;
            m.SetTextureScale("_MainTex", tiling);
            return m;
        }
    }
}
