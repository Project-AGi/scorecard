using UnityEngine;

namespace Emberline
{
    public class CameraController : MonoBehaviour
    {
        public Camera Follow;
        public Camera District;
        public Camera Reactor;
        public PlayerController Player;

        public float Height = 9.5f;
        public float Distance = 10.5f;
        public float Pitch = 52f;
        public float Smooth = 4.5f;
        public float ShakeAmount;

        void Start()
        {
            Follow = Find("MainCamera");
            District = Find("DistrictCamera");
            Reactor = Find("ReactorCamera");
            Player = FindObjectOfType<PlayerController>();
            if (Follow != null) Follow.priority = 20;
            if (District != null) District.priority = 10;
            if (Reactor != null) Reactor.priority = 10;
            Cut();
        }

        static Camera Find(string name)
        {
            GameObject go = GameObject.Find(name);
            return go != null ? go.GetComponent<Camera>() : null;
        }

        public void Cut()
        {
            if (Player == null || Follow == null) return;
            Follow.transform.position = Player.transform.position + new Vector3(0f, Height, -Distance);
            Follow.transform.rotation = Quaternion.Euler(Pitch, 0f, 0f);
        }

        void Update()
        {
            if (Player == null) Player = FindObjectOfType<PlayerController>();
            if (Player == null || Follow == null) return;
            if (Mode.Scene == "battle") return;

            bool inDistrict = Player.transform.position.z < 18f;
            bool inReactor = Player.transform.position.z > 30f;

            if (District != null) District.enabled = inDistrict;
            if (Reactor != null) Reactor.enabled = inReactor;
            Follow.enabled = !inDistrict && !inReactor;

            if (Follow.enabled)
            {
                Vector3 want = Player.transform.position + new Vector3(0f, Height, -Distance);
                if (ShakeAmount > 0.001f)
                {
                    want = want + new Vector3(Random.Range(-1f, 1f), Random.Range(-1f, 1f), 0f) * ShakeAmount;
                    ShakeAmount = Mathf.Max(0f, ShakeAmount - Time.deltaTime * 2.5f);
                }
                Follow.transform.position = Vector3.Lerp(Follow.transform.position, want, Time.deltaTime * Smooth);
                Follow.transform.rotation = Quaternion.Slerp(Follow.transform.rotation, Quaternion.Euler(Pitch, 0f, 0f), Time.deltaTime * Smooth);
            }
        }

        public void Shake(float amount)
        {
            ShakeAmount = Mathf.Max(ShakeAmount, amount);
        }
    }
}
