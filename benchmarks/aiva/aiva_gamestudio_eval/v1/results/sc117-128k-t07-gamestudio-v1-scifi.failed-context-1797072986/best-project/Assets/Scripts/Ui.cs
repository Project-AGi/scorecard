using System.Collections.Generic;
using UnityEngine;

namespace Emberline
{
    public class UiTheme
    {
        public Font Head;
        public Font Body;
        public Font Mono;
        public GUIStyle Title, HeadS, BodyS, SmallS, ButtonS, ButtonHot, Label, Toast;
        public Texture2D Frame, Glow;
        public Color Neon = new Color(0.35f, 0.92f, 1.00f);
        public Color Warn = new Color(1.00f, 0.55f, 0.15f);
        public Color Good = new Color(0.45f, 1.00f, 0.60f);
        public Color Bad = new Color(1.00f, 0.30f, 0.35f);
        public Color Ink = new Color(0.88f, 0.93f, 0.97f);

        public void Build()
        {
            Head = Pick("Impact", 22);
            Body = Pick("Segoe UI", 15);
            Mono = Pick("Consolas", 13);

            Frame = ProcTex.Frame();
            Glow = ProcTex.Glow();

            Title = Style(Head, 22, TextAnchor.MiddleCenter, Neon);
            HeadS = Style(Head, 17, TextAnchor.MiddleLeft, Ink);
            BodyS = Style(Body, 15, TextAnchor.UpperLeft, Ink);
            BodyS.wordWrap = true;
            BodyS.leading = 3;
            SmallS = Style(Mono, 12, TextAnchor.UpperLeft, new Color(0.72f, 0.80f, 0.86f));
            SmallS.wordWrap = true;
            SmallS.leading = 2;
            Label = Style(Mono, 13, TextAnchor.MiddleCenter, Ink);
            Toast = Style(Mono, 13, TextAnchor.MiddleCenter, Ink);

            ButtonS = Style(Body, 15, TextAnchor.MiddleCenter, Ink);
            ButtonS.normal.background = MakePanel(new Color(0.10f, 0.13f, 0.16f, 0.92f), new Color(0.30f, 0.42f, 0.50f, 0.9f));
            ButtonS.hover.background = MakePanel(new Color(0.14f, 0.30f, 0.36f, 0.95f), Neon);
            ButtonS.hover.textColor = Color.white;
            ButtonS.active.background = MakePanel(new Color(0.20f, 0.44f, 0.50f, 0.95f), Color.white);

            ButtonHot = new GUIStyle(ButtonS);
            ButtonHot.normal.background = MakePanel(new Color(0.20f, 0.13f, 0.06f, 0.94f), Warn);
            ButtonHot.hover.background = MakePanel(new Color(0.34f, 0.20f, 0.08f, 0.96f), new Color(1f, 0.8f, 0.4f));
        }

        static GUIStyle Style(Font f, int size, TextAnchor align, Color col)
        {
            GUIStyle s = new GUIStyle();
            s.font = f;
            s.fontSize = size;
            s.alignment = align;
            s.normal.textColor = col;
            return s;
        }

        Font Pick(string osName, int size)
        {
            try
            {
                Font f = Font.CreateDynamicFontFromOSFont(osName, size);
                if (f != null) return f;
            }
            catch { }
            try
            {
                Font f = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
                if (f != null) return f;
            }
            catch { }
            return Font.CreateDynamicFontFromOSFont("Arial", size);
        }

        public Texture2D MakePanel(Color fill, Color border)
        {
            int w = 24, h = 24;
            Texture2D t = new Texture2D(w, h, TextureFormat.RGBA32, false);
            Color[] px = new Color[w * h];
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++)
                {
                    bool edge = x == 0 || y == 0 || x == w - 1 || y == h - 1;
                    bool inner = x == 1 || y == 1 || x == w - 2 || y == h - 2;
                    if (edge) px[y * w + x] = border;
                    else if (inner) px[y * w + x] = fill * 1.3f;
                    else px[y * w + x] = fill;
                }
            t.SetPixels(px);
            t.Apply(false, true);
            return t;
        }
    }

    public class Ui : MonoBehaviour
    {
        public static Ui I;
        public UiTheme T;
        public List<Rect> Blocks = new List<Rect>();
        public string ToastMsg;
        public float ToastT;

        public void Start()
        {
            I = this;
            T = new UiTheme();
            T.Build();
        }

        public void Say(string msg) { ToastMsg = msg; ToastT = 3.0f; }

        public bool Blocked(Vector2 p)
        {
            foreach (Rect r in Blocks) if (r.Contains(p)) return true;
            return false;
        }

        public void BeginBlock(Rect r) { Blocks.Add(r); }
        public void EndBlocks() { Blocks.Clear(); }

        public void Panel(Rect r, string title, Color accent)
        {
            DrawFrame(r, accent);
            if (title == null) return;
            GUI.color = new Color(accent.r, accent.g, accent.b, 0.16f);
            GUI.DrawTexture(new Rect(r.x + 10f, r.y + 6f, r.width - 20f, 26f), Texture2D.whiteTexture);
            GUI.color = Color.white;
            GUI.Label(new Rect(r.x + 14f, r.y + 8f, r.width - 28f, 24f), title, T.HeadS);
            GUI.color = accent;
            GUI.DrawTexture(new Rect(r.x + 12f, r.y + 34f, r.width - 24f, 2f), Texture2D.whiteTexture);
            GUI.color = Color.white;
        }

        public void DrawFrame(Rect r, Color accent)
        {
            GUI.color = new Color(0.03f, 0.04f, 0.05f, 0.90f);
            GUI.DrawTexture(r, Texture2D.whiteTexture);
            GUI.color = new Color(0.16f, 0.18f, 0.21f, 0.90f);
            GUI.DrawTexture(new Rect(r.x, r.y, r.width, 3f), Texture2D.whiteTexture);
            GUI.DrawTexture(new Rect(r.x, r.y + r.height - 3f, r.width, 3f), Texture2D.whiteTexture);
            GUI.DrawTexture(new Rect(r.x, r.y, 3f, r.height), Texture2D.whiteTexture);
            GUI.DrawTexture(new Rect(r.x + r.width - 3f, r.y, 3f, r.height), Texture2D.whiteTexture);
            GUI.color = new Color(accent.r, accent.g, accent.b, 0.8f);
            GUI.DrawTexture(new Rect(r.x + 4f, r.y + 4f, 26f, 2f), Texture2D.whiteTexture);
            GUI.DrawTexture(new Rect(r.x + r.width - 30f, r.y + r.height - 6f, 26f, 2f), Texture2D.whiteTexture);
            GUI.DrawTexture(new Rect(r.x + 4f, r.y + r.height - 6f, 2f, 26f), Texture2D.whiteTexture);
            GUI.DrawTexture(new Rect(r.x + r.width - 6f, r.y + 4f, 2f, 26f), Texture2D.whiteTexture);
            GUI.color = Color.white;
        }

        public void Bar(Rect r, float v01, Color fill, Color back)
        {
            GUI.color = back;
            GUI.DrawTexture(r, Texture2D.whiteTexture);
            float w = Mathf.Clamp01(v01) * r.width;
            GUI.color = fill;
            GUI.DrawTexture(new Rect(r.x, r.y, w, r.height), Texture2D.whiteTexture);
            GUI.color = new Color(1f, 1f, 1f, 0.22f);
            GUI.DrawTexture(new Rect(r.x, r.y, w, Mathf.Min(2f, r.height * 0.4f)), Texture2D.whiteTexture);
            GUI.color = new Color(0f, 0f, 0f, 0.55f);
            GUI.DrawTexture(new Rect(r.x, r.y + r.height - 1f, r.width, 1f), Texture2D.whiteTexture);
            GUI.color = Color.white;
        }

        public void Text(Rect r, string s, GUIStyle style, Color c)
        {
            GUI.color = c;
            GUI.Label(r, s, style);
            GUI.color = Color.white;
        }

        public bool Button(Rect r, string label, bool hot)
        {
            return GUI.Button(r, label, hot ? T.ButtonHot : T.ButtonS);
        }

        public void OnGUI()
        {
            if (T == null) return;
            if (ToastT <= 0f) return;
            ToastT -= Time.deltaTime;
            float a = Mathf.Clamp01(ToastT);
            Rect r = new Rect(Screen.width * 0.5f - 200f, 96f, 400f, 34f);
            GUI.color = new Color(0.02f, 0.03f, 0.04f, 0.88f * a);
            GUI.DrawTexture(r, Texture2D.whiteTexture);
            GUI.color = new Color(T.Neon.r, T.Neon.g, T.Neon.b, a);
            GUI.DrawTexture(new Rect(r.x, r.y, r.width, 2f), Texture2D.whiteTexture);
            GUI.DrawTexture(new Rect(r.x, r.y + r.height - 2f, r.width, 2f), Texture2D.whiteTexture);
            GUI.color = new Color(1f, 1f, 1f, a);
            GUI.Label(new Rect(r.x, r.y + 6f, r.width, 22f), ToastMsg, T.Toast);
            GUI.color = Color.white;
        }
    }
}
