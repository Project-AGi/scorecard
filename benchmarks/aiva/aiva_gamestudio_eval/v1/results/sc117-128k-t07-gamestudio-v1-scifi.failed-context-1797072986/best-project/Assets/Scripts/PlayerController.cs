using UnityEngine;

namespace Emberline
{
    public static class Mode
    {
        public static bool Locked;
        public static string Scene = "world";
    }

    public class PlayerController : MonoBehaviour
    {
        public Transform Body;
        public Transform Rim;
        public Camera Cam;
        public float Speed = 5.2f;
        public float Sprint = 8.4f;
        public int Leader = 0;

        Vector3 _vel;
        float _bob;

        public void Setup(Transform body, Transform rim, Camera cam)
        {
            Body = body;
            Rim = rim;
            Cam = cam;
        }

        void Update()
        {
            if (Mode.Locked)
            {
                ApplyCamera();
                return;
            }

            float h = Input.GetAxisRaw("Horizontal");
            float v = Input.GetAxisRaw("Vertical");
            Vector3 dir = new Vector3(h, 0f, v);
            if (Cam != null)
            {
                Vector3 fwd = Vector3.ProjectOnPlane(Cam.transform.forward, Vector3.up);
                Vector3 right = Vector3.ProjectOnPlane(Cam.transform.right, Vector3.up);
                if (fwd.sqrMagnitude > 0.001f) fwd.Normalize();
                if (right.sqrMagnitude > 0.001f) right.Normalize();
                dir = fwd * v + right * h;
            }
            bool moving = dir.sqrMagnitude > 0.01f;
            bool run = Input.GetKey(KeyCode.LeftShift) || Input.GetKey(KeyCode.RightShift);
            float sp = run ? Sprint : Speed;

            Vector3 want = dir.normalized * sp;
            _vel = Vector3.Lerp(_vel, want, Time.deltaTime * 12f);

            Vector3 next = transform.position + _vel * Time.deltaTime;
            transform.position = World.Collide(next, 0.55f);

            if (moving)
            {
                Quaternion look = Quaternion.LookRotation(new Vector3(_vel.x, 0f, _vel.z), Vector3.up);
                if (Body != null)
                {
                    Body.rotation = Quaternion.Slerp(Body.rotation, look, Time.deltaTime * 12f);
                    _bob += Time.deltaTime * sp * 1.6f;
                    Body.localPosition = new Vector3(0f, Mathf.Abs(Mathf.Sin(_bob)) * 0.09f, 0f);
                }
            }
            else if (Body != null)
            {
                Body.localPosition = Vector3.Lerp(Body.localPosition, Vector3.zero, Time.deltaTime * 8f);
            }

            if (Rim != null && Cam != null)
                Rim.rotation = Quaternion.LookRotation(transform.position - Cam.transform.position, Vector3.up);

            ApplyCamera();

            if (Input.GetKeyDown(KeyCode.Tab))
            {
                Leader = (Leader + 1) % 3;
                ProcAudio.Confirm();
                if (Ui.I != null) Ui.I.Say("Leader: " + DB.HeroNames[Leader]);
            }
        }

        void ApplyCamera()
        {
            if (Cam == null) return;
            Vector3 want = transform.position + new Vector3(0f, 9.5f, -10.5f);
            Cam.transform.position = Vector3.Lerp(Cam.transform.position, want, Time.deltaTime * 4.5f);
            Cam.transform.rotation = Quaternion.Slerp(Cam.transform.rotation, Quaternion.Euler(52f, 0f, 0f), Time.deltaTime * 4.5f);
        }

        public Vector3 Foot() { return transform.position; }
    }
}
