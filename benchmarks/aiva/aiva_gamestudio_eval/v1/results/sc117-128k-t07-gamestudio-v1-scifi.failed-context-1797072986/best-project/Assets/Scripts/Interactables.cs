using UnityEngine;

namespace Emberline
{
    public class Interactable : MonoBehaviour
    {
        public string Id;
        public string Label;
        public float Radius = 2.2f;
        public System.Func<bool> Available;

        public bool Near(PlayerController pc)
        {
            if (pc == null) return false;
            if (Available != null && !Available()) return false;
            Vector3 d = transform.position - pc.transform.position;
            d.y = 0f;
            return d.sqrMagnitude <= Radius * Radius;
        }
    }

    public class Pickup : MonoBehaviour
    {
        public string ItemId;
        public int Count = 1;
        public bool Taken;
        public Transform Spin;

        void Update()
        {
            if (Spin != null) Spin.Rotate(0f, 90f * Time.deltaTime, 0f);
            if (Taken) return;
            PlayerController pc = FindObjectOfType<PlayerController>();
            if (pc == null) return;
            Vector3 d = transform.position - pc.transform.position;
            d.y = 0f;
            if (d.sqrMagnitude < 2.6f)
            {
                Taken = true;
                G.I.Add(ItemId, Count);
                ItemDef def = Items.Get(ItemId);
                if (Ui.I != null) Ui.I.Say("Picked up " + (def != null ? def.Name : ItemId) + " x" + Count);
                ProcAudio.Confirm();
                gameObject.SetActive(false);
            }
        }
    }

    public class WorldFx : MonoBehaviour
    {
        public Transform Emitter;
        public int Count = 24;
        float[] _life;
        float[] _speed;

        void Awake()
        {
            _life = new float[Count];
            _speed = new float[Count];
            for (int i = 0; i < Count; i++)
            {
                _life[i] = G.Rng(0f, 3f);
                _speed[i] = G.Rng(0.6f, 1.6f);
            }
        }

        void Update()
        {
            if (Emitter == null) return;
            int kids = Mathf.Max(1, Emitter.childCount);
            for (int i = 0; i < Count; i++)
            {
                _life[i] += Time.deltaTime * _speed[i];
                if (_life[i] > 3f) _life[i] = 0f;
                Transform child = Emitter.GetChild(i % kids);
                float t = _life[i] / 3f;
                child.localPosition = new Vector3(Mathf.Sin(i * 2.1f) * t * 0.8f, t * 3.4f, Mathf.Cos(i * 1.7f) * t * 0.8f);
                float s = 0.25f + t * 1.1f;
                child.localScale = new Vector3(s, s, s);
            }
        }
    }
}
