using UnityEngine;

namespace Emberline
{
    public class ProcAudio : MonoBehaviour
    {
        public static ProcAudio I;

        AudioSource _src;
        float _droneTarget = 0.05f;
        float _droneLevel = 0.05f;

        public void Start()
        {
            I = this;
            _src = gameObject.AddComponent<AudioSource>();
            _src.loop = true;
            _src.playOnAwake = false;
            _src.volume = _droneLevel;
            _src.clip = MakeClip();
            _src.Play();
        }

        AudioClip MakeClip()
        {
            int rate = 22050;
            int len = rate * 4;
            float[] data = new float[len];
            float p2 = 0f;
            for (int i = 0; i < len; i++)
            {
                float t = i / (float)rate;
                float sweep = Mathf.Sin(2f * Mathf.PI * 0.07f * t);
                float baseHz = 55f + sweep * 6f;
                float a = Mathf.Sin(2f * Mathf.PI * baseHz * t);
                float b = Mathf.Sin(2f * Mathf.PI * baseHz * 1.5f * t + 0.7f) * 0.4f;
                float c = Mathf.Sin(2f * Mathf.PI * baseHz * 4.02f * t) * 0.12f;
                float breath = (Mathf.PerlinNoise(t * 0.9f, 3.1f) - 0.5f) * 0.5f;
                p2 = p2 * 0.99f + (Mathf.PerlinNoise(t * 3f, 9.2f) - 0.5f) * 0.01f;
                float v = (a + b + c) * 0.35f + breath * 0.10f + p2 * 0.6f;
                float fade = Mathf.SmoothStep(0f, 1f, Mathf.Min(t / 0.5f, (4f - t) / 0.5f));
                data[i] = Mathf.Clamp(v * fade, -1f, 1f);
            }
            AudioClip clip = AudioClip.Create("emberline_drone", len, 1, rate, false);
            clip.SetData(data, 0);
            return clip;
        }

        public void Mood(string m)
        {
            _droneTarget = m == "battle" ? 0.09f : (m == "reactor" ? 0.08f : 0.05f);
        }

        void Update()
        {
            _droneLevel = Mathf.Lerp(_droneLevel, _droneTarget, Time.deltaTime * 0.8f);
            if (_src != null) _src.volume = _droneLevel;
        }

        public static void Blip() { Tone(880f, 0.05f, 0.06f); }

        public static void Confirm()
        {
            Tone(523f, 0.07f, 0.08f);
            Tone(784f, 0.09f, 0.07f);
        }

        public static void Back()
        {
            Tone(300f, 0.07f, 0.07f);
        }

        public static void Hit(bool heavy)
        {
            int rate = 22050;
            int len = (int)(rate * (heavy ? 0.28f : 0.16f));
            float[] d = new float[len];
            float ph = 0f;
            for (int i = 0; i < len; i++)
            {
                float t = i / (float)rate;
                float env = Mathf.Exp(-t * (heavy ? 12f : 22f));
                float f = heavy ? 90f : 220f;
                ph += 2f * Mathf.PI * (f + 300f * Mathf.Exp(-t * 25f)) / rate;
                float noise = (Mathf.PerlinNoise(t * 90f, 4f) - 0.5f) * 2f;
                d[i] = Mathf.Clamp((Mathf.Sin(ph) * 0.8f + noise * 0.5f) * env, -1f, 1f);
            }
            OneShot(d, rate, heavy ? 0.5f : 0.35f);
        }

        public static void Heal()
        {
            int rate = 22050;
            int len = (int)(rate * 0.5f);
            float[] d = new float[len];
            for (int i = 0; i < len; i++)
            {
                float t = i / (float)rate;
                float env = Mathf.Sin(Mathf.PI * Mathf.Clamp(t / 0.5f, 0f, 1f));
                float f = 440f + 380f * t;
                d[i] = Mathf.Sin(2f * Mathf.PI * f * t) * env * 0.25f;
            }
            OneShot(d, rate, 0.4f);
        }

        public static void Sting(bool win)
        {
            int rate = 22050;
            int len = (int)(rate * 1.4f);
            float[] d = new float[len];
            float[] notes = win ? new float[] { 392f, 523f, 659f, 784f } : new float[] { 330f, 262f, 208f, 165f };
            for (int i = 0; i < len; i++)
            {
                float t = i / (float)rate;
                int idx = Mathf.Min(notes.Length - 1, (int)(t / 0.3f));
                float lt = t - idx * 0.3f;
                float env = Mathf.Exp(-lt * 3.2f) * (lt > 0.02f ? 1f : lt / 0.02f);
                float f = notes[idx];
                float v = (Mathf.Sin(2f * Mathf.PI * f * t) * 0.5f + Mathf.Sin(2f * Mathf.PI * f * 2f * t) * 0.22f) * env;
                d[i] = Mathf.Clamp(v, -1f, 1f);
            }
            OneShot(d, rate, 0.55f);
        }

        static void Tone(float hz, float dur, float vol)
        {
            int rate = 22050;
            int len = (int)(rate * dur);
            float[] d = new float[len];
            for (int i = 0; i < len; i++)
            {
                float t = i / (float)rate;
                float env = Mathf.Exp(-t * (6f / dur));
                d[i] = Mathf.Sin(2f * Mathf.PI * hz * t) * env;
            }
            OneShot(d, rate, vol);
        }

        static void OneShot(float[] data, int rate, float vol)
        {
            AudioClip c = AudioClip.Create("sfx", data.Length, 1, rate, false);
            c.SetData(data, 0);
            GameObject go = new GameObject("sfx");
            AudioSource s = go.AddComponent<AudioSource>();
            s.clip = c;
            s.volume = Mathf.Clamp01(vol);
            s.spatialize = false;
            s.Play();
            Destroy(go, data.Length / rate + 0.4f);
        }
    }
}
