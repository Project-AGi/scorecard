using System.Collections.Generic;
using UnityEngine;

namespace Emberline
{
    public static class World
    {
        public class Block
        {
            public Vector3 Center;
            public Vector3 Size;

            public Block(Vector3 center, Vector3 size)
            {
                Center = center;
                Size = size;
            }
        }

        public static readonly List<Block> Blocks = new List<Block>();

        public static void Reset()
        {
            Blocks.Clear();
        }

        public static void Add(Block b)
        {
            Blocks.Add(b);
        }

        public static Vector3 Collide(Vector3 want, float radius)
        {
            Vector3 p = want;
            for (int i = 0; i < Blocks.Count; i++)
            {
                Block b = Blocks[i];
                float hx = b.Size.x * 0.5f + radius;
                float hz = b.Size.z * 0.5f + radius;
                float dx = p.x - b.Center.x;
                float dz = p.z - b.Center.z;
                if (Mathf.Abs(dx) < hx && Mathf.Abs(dz) < hz)
                {
                    float ox = hx - Mathf.Abs(dx);
                    float oz = hz - Mathf.Abs(dz);
                    if (ox < oz) p.x = b.Center.x + (dx >= 0f ? hx : -hx);
                    else p.z = b.Center.z + (dz >= 0f ? hz : -hz);
                }
            }
            p.x = Mathf.Clamp(p.x, -66f, 66f);
            p.z = Mathf.Clamp(p.z, -60f, 84f);
            return p;
        }
    }

    public class QuestDirector : MonoBehaviour
    {
        public int PumpsCount;
        public bool PumpsDone;
        public bool BossStarted;
        public bool WinShown;

        public void Reset()
        {
            PumpsCount = 0;
            PumpsDone = false;
            BossStarted = false;
            WinShown = false;
        }

        public void OnPump()
        {
            PumpsCount++;
            PumpsDone = PumpsCount >= 2;
            ProcAudio.Confirm();
            if (Ui.I != null) Ui.I.Say("Coolant pump " + PumpsCount + " restarted.");
        }

        public static QuestDirector Find()
        {
            QuestDirector q = FindObjectOfType<QuestDirector>();
            if (q == null) q = FindObjectOfType<Game>().GetComponent<QuestDirector>();
            return q;
        }
    }
}
