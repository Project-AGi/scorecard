using UnityEngine;
using UnityEditor;
using Emberline;

namespace Emberline.EditorTools
{
    public static class SceneBuilder
    {
        static Material _wall, _wall2, _metal, _metalDark, _neon, _neon2, _neon3, _glass, _floor, _floorWet, _ground, _rust, _copper, _steam, _dark, _holo, _hazard;
        static GameObject _root;
        static readonly Vector3 DistrictSpawn = new Vector3(0f, 0f, -30f);
        static readonly Vector3 PodSpawn = new Vector3(22f, 0f, -1f);

        [MenuItem("Assets/Build Emberline Scene")]
        public static void BuildMenu()
        {
            Build();
        }

        public static void Build()
        {
            _root = new GameObject("EMBERLINE_WORLD");
            Materials();

            Camera cam = CameraFor("MainCamera", new Vector3(0f, 10f, -42f), Quaternion.Euler(52f, 0f, 0f), 45f);
            CameraFor("DistrictCamera", new Vector3(0f, 24f, -44f), Quaternion.Euler(58f, 0f, 0f), 55f);
            CameraFor("ReactorCamera", new Vector3(0f, 20f, 32f), Quaternion.Euler(48f, 0f, 0f), 55f);

            Lighting();
            Ground();
            BuildDistrict();
            BuildKilnNine();
            BuildSump();
            BuildArena();

            PlayerController pc = BuildParty();
            Game game = _root.AddComponent<Game>();
            game.NewGame();
            game.LastPos = DistrictSpawn;
            pc.transform.position = DistrictSpawn;

            _root.AddComponent<CameraController>();
            _root.AddComponent<Ui>();
            _root.AddComponent<ProcAudio>();
            _root.AddComponent<Menu>();
            _root.AddComponent<BattleScene>();
            _root.AddComponent<Hud>();
            _root.AddComponent<QuestDirector>();
            _root.AddComponent<DeathRespawn>();

            if (Ui.I != null) Ui.I.Say("CINDER ROW. Find FOREMAN KAIN.");
            Debug.Log("EMBERLINE scene built: " + _root.transform.childCount + " roots.");
        }

        static void Materials()
        {
            _wall = ProcTex.Textured("wall_panel", new Color(0.20f, 0.21f, 0.24f), 0.55f, 0.35f, ProcTex.Grid(), new Vector2(6f, 3f));
            _wall2 = ProcTex.Textured("wall_rust", new Color(0.34f, 0.22f, 0.16f), 0.35f, 0.25f, ProcTex.Noise(), new Vector2(4f, 4f));
            _metal = ProcTex.Mat("brushed_metal", new Color(0.55f, 0.58f, 0.62f), 0.9f, 0.75f, Color.black, 0f);
            _metalDark = ProcTex.Mat("dark_metal", new Color(0.13f, 0.14f, 0.17f), 0.85f, 0.6f, Color.black, 0f);
            _neon = ProcTex.Mat("neon_cyan", new Color(0.05f, 0.10f, 0.12f), 0.2f, 0.6f, new Color(0.30f, 0.92f, 1.00f), 2.6f);
            _neon2 = ProcTex.Mat("neon_amber", new Color(0.12f, 0.07f, 0.02f), 0.2f, 0.6f, new Color(1.00f, 0.55f, 0.14f), 2.4f);
            _neon3 = ProcTex.Mat("neon_magenta", new Color(0.12f, 0.03f, 0.07f), 0.2f, 0.6f, new Color(1.00f, 0.30f, 0.62f), 2.4f);
            _glass = ProcTex.Mat("glass", new Color(0.10f, 0.22f, 0.26f), 0.2f, 0.95f, new Color(0.16f, 0.55f, 0.62f), 0.9f);
            _floor = ProcTex.Textured("deck_floor", new Color(0.16f, 0.17f, 0.19f), 0.6f, 0.45f, ProcTex.Grid(), new Vector2(24f, 24f));
            _floorWet = ProcTex.Textured("wet_sump", new Color(0.10f, 0.13f, 0.12f), 0.4f, 0.85f, ProcTex.Noise(), new Vector2(10f, 10f));
            _ground = ProcTex.Textured("ground", new Color(0.09f, 0.09f, 0.11f), 0.3f, 0.4f, ProcTex.Noise(), new Vector2(40f, 40f));
            _rust = ProcTex.Textured("rust_plate", new Color(0.42f, 0.24f, 0.12f), 0.4f, 0.3f, ProcTex.Noise(), new Vector2(3f, 3f));
            _copper = ProcTex.Mat("copper", new Color(0.72f, 0.42f, 0.20f), 0.95f, 0.8f, Color.black, 0f);
            _steam = ProcTex.Mat("steam", new Color(0.80f, 0.86f, 0.90f), 0f, 0.2f, new Color(0.35f, 0.42f, 0.48f), 0.4f);
            _dark = ProcTex.Mat("blackout", new Color(0.04f, 0.04f, 0.05f), 0.4f, 0.3f, Color.black, 0f);
            _holo = ProcTex.Mat("holo", new Color(0.10f, 0.35f, 0.40f), 0f, 0.5f, new Color(0.35f, 0.95f, 1.00f), 1.6f);
            _hazard = ProcTex.Textured("hazard", new Color(0.90f, 0.62f, 0.08f), 0.4f, 0.4f, ProcTex.Grid(), new Vector2(2f, 1f));
        }

        static Camera CameraFor(string name, Vector3 pos, Quaternion rot, float fov)
        {
            GameObject go = new GameObject(name);
            go.transform.parent = _root.transform;
            go.transform.position = pos;
            go.transform.rotation = rot;
            Camera c = go.AddComponent<Camera>();
            c.fieldOfView = fov;
            c.farClipPlane = 400f;
            c.nearClipPlane = 0.2f;
            c.backgroundColor = new Color(0.02f, 0.025f, 0.035f);
            c.clearFlags = CameraClearFlags.SolidColor;
            c.allowHDR = false;
            go.AddComponent<AudioListener>();
            return c;
        }

        static void Lighting()
        {
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.ambientLight = new Color(0.10f, 0.12f, 0.16f);
            RenderSettings.fog = true;
            RenderSettings.fogColor = new Color(0.06f, 0.08f, 0.11f);
            RenderSettings.fogMode = UnityEngine.Rendering.FogMode.Exponential;
            RenderSettings.fogDensity = 0.014f;

            GameObject sun = new GameObject("HarshKey");
            sun.transform.parent = _root.transform;
            sun.transform.position = new Vector3(18f, 30f, -20f);
            sun.transform.rotation = Quaternion.Euler(58f, -35f, 0f);
            Light l = sun.AddComponent<Light>();
            l.type = LightType.Directional;
            l.color = new Color(0.72f, 0.80f, 0.95f);
            l.intensity = 0.85f;
            l.shadows = LightShadows.Soft;

            LightFill(new Vector3(0f, 9f, -20f), new Color(0.30f, 0.85f, 1.00f), 2.2f, 26f);
            LightFill(new Vector3(-22f, 7f, -6f), new Color(1.00f, 0.45f, 0.15f), 1.8f, 20f);
            LightFill(new Vector3(22f, 7f, -2f), new Color(1.00f, 0.32f, 0.60f), 1.8f, 20f);
            LightFill(new Vector3(0f, 12f, 48f), new Color(1.00f, 0.42f, 0.10f), 3.0f, 34f);
            LightFill(new Vector3(12f, 6f, 40f), new Color(0.55f, 1.00f, 0.35f), 1.4f, 18f);
        }

        static void LightFill(Vector3 pos, Color col, float intensity, float range)
        {
            GameObject go = new GameObject("light_" + pos.x + "_" + pos.z);
            go.transform.parent = _root.transform;
            go.transform.position = pos;
            Light l = go.AddComponent<Light>();
            l.type = LightType.Point;
            l.color = col;
            l.intensity = intensity;
            l.range = range;
        }

        static GameObject Box(string name, Vector3 pos, Vector3 scale, Material mat, Quaternion rot)
        {
            GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            go.transform.position = pos;
            go.transform.localScale = scale;
            go.transform.rotation = rot;
            go.GetComponent<Renderer>().sharedMaterial = mat;
            return go;
        }

        static GameObject Cyl(string name, Vector3 pos, Vector3 scale, Material mat)
        {
            GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            go.name = name;
            go.transform.position = pos;
            go.transform.localScale = scale;
            go.GetComponent<Renderer>().sharedMaterial = mat;
            return go;
        }

        static GameObject Sph(string name, Vector3 pos, Vector3 scale, Material mat)
        {
            GameObject go = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            go.name = name;
            go.transform.position = pos;
            go.transform.localScale = scale;
            go.GetComponent<Renderer>().sharedMaterial = mat;
            return go;
        }

        static void Ground()
        {
            GameObject g = GameObject.CreatePrimitive(PrimitiveType.Plane);
            g.name = "Ground";
            g.transform.parent = _root.transform;
            g.transform.position = new Vector3(0f, 0f, 10f);
            g.transform.localScale = new Vector3(14f, 1f, 14f);
            g.GetComponent<Renderer>().sharedMaterial = _ground;
        }

        static void BuildDistrict()
        {
            GameObject area = new GameObject("CINDER_ROW");
            area.transform.parent = _root.transform;

            Box("street_deck", new Vector3(0f, 0.06f, -18f), new Vector3(46f, 0.12f, 44f), _floor, Quaternion.identity).transform.parent = area.transform;

            for (int i = 0; i < 10; i++)
            {
                float x = -20f + i * 4.4f;
                float h = 9f + (i % 4) * 4.5f;
                GameObject b = Box("block_" + i, new Vector3(x, h * 0.5f, -2f), new Vector3(4.0f, h, 7f), (i % 3 == 0) ? _wall2 : _wall, Quaternion.identity);
                b.transform.parent = area.transform;
                World.Add(new World.Block(new Vector3(x, h * 0.5f, -2f), new Vector3(4.2f, h, 7.2f)));

                for (int f = 0; f < 3; f++)
                    Box("win", new Vector3(x, 2.5f + f * 3.0f, 1.55f), new Vector3(2.6f, 1.4f, 0.12f), _glass, Quaternion.identity).transform.parent = area.transform;

                Box("sign_" + i, new Vector3(x, h - 1.2f, 1.7f), new Vector3(3.2f, 0.9f, 0.14f), (i % 2 == 0) ? _neon : _neon3, Quaternion.identity).transform.parent = area.transform;
                Cyl("pole_" + i, new Vector3(x + 2.2f, 2.4f, -14f), new Vector3(0.22f, 2.4f, 0.22f), _metalDark).transform.parent = area.transform;
                Sph("lamp_" + i, new Vector3(x + 2.2f, 4.9f, -14f), new Vector3(0.7f, 0.7f, 0.7f), _neon).transform.parent = area.transform;
            }

            GameObject shop = Box("OKONJO_EXCHANGE", new Vector3(-22f, 3f, -6f), new Vector3(9f, 6f, 6f), _metalDark, Quaternion.identity);
            shop.transform.parent = area.transform;
            Box("shop_sign", new Vector3(-22f, 6.6f, -2.6f), new Vector3(8f, 1.2f, 0.2f), _neon2, Quaternion.identity).transform.parent = area.transform;
            Box("shop_glass", new Vector3(-22f, 2.4f, -2.9f), new Vector3(7f, 3.4f, 0.2f), _glass, Quaternion.identity).transform.parent = area.transform;
            World.Add(new World.Block(new Vector3(-22f, 3f, -6f), new Vector3(9f, 6f, 6f)));
            Interact(area, "shop", "OKONJO EXCHANGE - TRADE", new Vector3(-22f, 0f, -1.2f), 2.6f);

            GameObject pod = Box("EMBERLINE_POD", new Vector3(22f, 3f, -6f), new Vector3(8f, 6f, 6f), _metalDark, Quaternion.identity);
            pod.transform.parent = area.transform;
            Box("pod_sign", new Vector3(22f, 6.6f, -2.6f), new Vector3(7f, 1.2f, 0.2f), _neon3, Quaternion.identity).transform.parent = area.transform;
            for (int i = 0; i < 3; i++)
                Cyl("pod_cap_" + i, new Vector3(19.4f + i * 2.6f, 1.6f, -2.4f), new Vector3(1.0f, 1.6f, 1.0f), _glass).transform.parent = area.transform;
            World.Add(new World.Block(new Vector3(22f, 3f, -6f), new Vector3(8f, 6f, 6f)));
            Interact(area, "inn", "THE EMBERLINE - REST AND SAVE", new Vector3(22f, 0f, -1.2f), 2.8f);

            Interact(area, "foreman", "FOREMAN DOLTH KAIN", Npcs.ById("foreman").Pos, Npcs.ById("foreman").R);
            Interact(area, "broker", "MIRA OKONJO", Npcs.ById("broker").Pos, Npcs.ById("broker").R);
            Interact(area, "keeper", "POD KEEPER VESS", Npcs.ById("keeper").Pos, Npcs.ById("keeper").R);

            for (int i = 0; i < 6; i++)
            {
                GameObject crate = Box("crate_" + i, new Vector3(-8f + i * 3.4f, 0.7f, -24f + (i % 2) * 2f), new Vector3(1.4f, 1.4f, 1.4f), _rust, Quaternion.Euler(0f, i * 17f, 0f));
                crate.transform.parent = area.transform;
                World.Add(new World.Block(crate.transform.position, new Vector3(1.5f, 1.5f, 1.5f)));
            }

            Pickup(area, "gel", new Vector3(-6f, 1f, -22f));
            Pickup(area, "cell", new Vector3(9f, 1f, -26f));
        }

        static void BuildKilnNine()
        {
            GameObject area = new GameObject("KILN_NINE");
            area.transform.parent = _root.transform;

            Cyl("kiln_shell", new Vector3(0f, 11f, 62f), new Vector3(16f, 11f, 16f), _metalDark).transform.parent = area.transform;
            Cyl("kiln_core", new Vector3(0f, 12f, 62f), new Vector3(5f, 12f, 5f), _neon2).transform.parent = area.transform;
            for (int i = 0; i < 4; i++)
            {
                float a = i * Mathf.PI * 0.5f;
                Cyl("stack_" + i, new Vector3(Mathf.Cos(a) * 13f, 13f, 62f + Mathf.Sin(a) * 13f), new Vector3(2.4f, 13f, 2.4f), _rust).transform.parent = area.transform;
                Steam(area, new Vector3(Mathf.Cos(a) * 13f, 26f, 62f + Mathf.Sin(a) * 13f));
            }
            World.Add(new World.Block(new Vector3(0f, 11f, 62f), new Vector3(30f, 22f, 30f)));

            Box("gantry", new Vector3(0f, 6f, 44f), new Vector3(26f, 0.6f, 4f), _metal, Quaternion.identity).transform.parent = area.transform;
            for (int i = 0; i < 8; i++)
                Box("rail_post_" + i, new Vector3(-12f + i * 3.4f, 3f, 44f), new Vector3(0.3f, 6f, 0.3f), _metalDark, Quaternion.identity).transform.parent = area.transform;

            for (int i = 0; i < 5; i++)
            {
                GameObject pipe = Cyl("pipe_" + i, new Vector3(-16f + i * 8f, 4f, 54f), new Vector3(0.8f, 4f, 0.8f), _copper);
                pipe.transform.rotation = Quaternion.Euler(90f, 0f, 0f);
                pipe.transform.parent = area.transform;
            }

            Box("gate", new Vector3(0f, 3f, 34f), new Vector3(10f, 6f, 1f), _metalDark, Quaternion.identity).transform.parent = area.transform;
            Box("gate_sign", new Vector3(0f, 7f, 33.4f), new Vector3(9f, 1.2f, 0.2f), _neon2, Quaternion.identity).transform.parent = area.transform;
            World.Add(new World.Block(new Vector3(0f, 3f, 34f), new Vector3(10f, 6f, 1.2f)));

            GameObject marker = new GameObject("boss_marker");
            marker.transform.parent = area.transform;
            marker.transform.position = new Vector3(0f, 0f, 58f);
            Cyl("boss_ring", Vector3.zero, new Vector3(3f, 0.1f, 3f), _neon2).transform.parent = marker.transform;
            Sph("boss_orb", new Vector3(0f, 2f, 0f), new Vector3(1.2f, 1.2f, 1.2f), _holo).transform.parent = marker.transform;

            Interact(area, "sela", "SELA VURN", Npcs.ById("sela").Pos, Npcs.ById("sela").R);
            Interact(area, "watcher", "SCRAP-JACK", Npcs.ById("watcher").Pos, Npcs.ById("watcher").R);

            Pickup(area, "tonic", new Vector3(-10f, 1f, 40f));
            Pickup(area, "core_sear", new Vector3(11f, 1f, 46f));
        }

        static void BuildSump()
        {
            GameObject area = new GameObject("THE_SUMP");
            area.transform.parent = _root.transform;

            Box("sump_water", new Vector3(12f, 0.08f, 40f), new Vector3(34f, 0.16f, 26f), _floorWet, Quaternion.identity).transform.parent = area.transform;

            for (int i = 0; i < 9; i++)
            {
                float x = 2f + (i % 3) * 8f;
                float z = 32f + (i / 3) * 7f;
                float h = 2.4f + (i % 3) * 0.5f;
                GameObject shack = Box("shanty_" + i, new Vector3(x, h * 0.5f, z), new Vector3(5f, h, 5f), (i % 2 == 0) ? _rust : _wall2, Quaternion.Euler(0f, (i * 23f) % 40f - 20f, 0f));
                shack.transform.parent = area.transform;
                World.Add(new World.Block(shack.transform.position, new Vector3(5f, h, 5f)));
                Box("shack_trim_" + i, new Vector3(x, h - 0.2f, z), new Vector3(5.4f, 0.18f, 5.4f), (i % 3 == 0) ? _neon3 : _neon, Quaternion.Euler(0f, shack.transform.rotation.eulerAngles.y, 0f)).transform.parent = area.transform;
                Cyl("stilt_" + i, new Vector3(x + 2.6f, 0.6f, z + 2.6f), new Vector3(0.25f, 0.6f, 0.25f), _metalDark).transform.parent = area.transform;
            }

            for (int i = 0; i < 2; i++)
            {
                GameObject pump = Cyl("pump_" + i, new Vector3(-4f + i * 12f, 1.6f, 30f), new Vector3(1.6f, 1.6f, 1.6f), _metal);
                pump.transform.parent = area.transform;
                Sph("pump_lamp_" + i, new Vector3(-4f + i * 12f, 3.6f, 30f), new Vector3(0.9f, 0.9f, 0.9f), _holo).transform.parent = area.transform;
                Interact(area, "pump" + i, "COOLANT PUMP " + (i + 1), new Vector3(-4f + i * 12f, 0f, 28f), 2.4f);
                Steam(area, new Vector3(-4f + i * 12f, 3.6f, 30f));
            }

            Interact(area, "urchin", "PIG-WATT", Npcs.ById("urchin").Pos, Npcs.ById("urchin").R);
            Pickup(area, "stim", new Vector3(18f, 1f, 36f));
            Pickup(area, "core_mend", new Vector3(6f, 1f, 44f));
        }

        static void BuildArena()
        {
            GameObject arena = new GameObject("BATTLE_ARENA");
            arena.transform.parent = _root.transform;
            Box("arena_deck", new Vector3(0f, 0.1f, -120f), new Vector3(40f, 0.2f, 26f), _floor, Quaternion.identity).transform.parent = arena.transform;
            for (int i = 0; i < 6; i++)
                Cyl("arena_pillar_" + i, new Vector3(-15f + i * 6f, 5f, -108f), new Vector3(1.2f, 5f, 1.2f), _metalDark).transform.parent = arena.transform;
            Box("arena_backwall", new Vector3(0f, 7f, -132f), new Vector3(40f, 14f, 1.2f), _wall, Quaternion.identity).transform.parent = arena.transform;
            Box("arena_neon", new Vector3(0f, 12f, -131f), new Vector3(30f, 1.4f, 0.3f), _neon, Quaternion.identity).transform.parent = arena.transform;
            BattleScene.ArenaAnchor = new Vector3(0f, 0f, -120f);
        }

        static GameObject BuildParty()
        {
            GameObject pc = new GameObject("PLAYER");
            pc.transform.position = DistrictSpawn;
            GameObject body = new GameObject("body");
            body.transform.parent = pc.transform;
            Material leader = ProcTex.Mat("leader_plate", DB.HeroColor[0], 0.6f, 0.6f, DB.HeroColor[0], 0.35f);
            Box("torso", new Vector3(0f, 1.05f, 0f), new Vector3(0.7f, 1.0f, 0.45f), leader, Quaternion.identity).transform.parent = body.transform;
            Sph("head", new Vector3(0f, 1.75f, 0f), new Vector3(0.42f, 0.42f, 0.42f), _metal).transform.parent = body.transform;
            Box("visor", new Vector3(0f, 1.78f, 0.22f), new Vector3(0.34f, 0.12f, 0.08f), _neon, Quaternion.identity).transform.parent = body.transform;
            Box("pack", new Vector3(0f, 1.15f, -0.34f), new Vector3(0.6f, 0.8f, 0.22f), _metalDark, Quaternion.identity).transform.parent = body.transform;
            Box("weapon", new Vector3(0.62f, 1.15f, 0.35f), new Vector3(0.16f, 0.16f, 1.5f), _hazard, Quaternion.Euler(-18f, 0f, 0f)).transform.parent = body.transform;
            Box("leg_l", new Vector3(-0.2f, 0.35f, 0f), new Vector3(0.24f, 0.7f, 0.28f), _metalDark, Quaternion.identity).transform.parent = body.transform;
            Box("leg_r", new Vector3(0.2f, 0.35f, 0f), new Vector3(0.24f, 0.7f, 0.28f), _metalDark, Quaternion.identity).transform.parent = body.transform;

            GameObject rim = new GameObject("rim");
            rim.transform.parent = pc.transform;
            Sph("rim_glow", Vector3.zero, new Vector3(1.6f, 0.12f, 1.6f), _holo).transform.parent = rim.transform;

            PlayerController ctl = pc.AddComponent<PlayerController>();
            ctl.Setup(body.transform, rim.transform, Camera.main);
            return pc;
        }

        static void Interact(GameObject parent, string id, string label, Vector3 pos, float radius)
        {
            GameObject go = new GameObject("npc_" + id);
            go.transform.parent = parent.transform;
            go.transform.position = pos;
            NpcDef def = Npcs.ById(id);
            Color col = def != null ? Hex(def.Color) : new Color(0.6f, 0.8f, 1f);
            Material skin = ProcTex.Mat("npc_skin_" + id, col, 0.4f, 0.5f, col, 0.5f);
            Box("npc_torso", new Vector3(0f, 1.0f, 0f), new Vector3(0.62f, 1.0f, 0.42f), skin, Quaternion.identity).transform.parent = go.transform;
            Sph("npc_head", new Vector3(0f, 1.68f, 0f), new Vector3(0.4f, 0.4f, 0.4f), _metal).transform.parent = go.transform;
            Box("npc_badge", new Vector3(0f, 2.2f, 0f), new Vector3(0.5f, 0.1f, 0.5f), _neon, Quaternion.identity).transform.parent = go.transform;
            Interactable it = go.AddComponent<Interactable>();
            it.Id = id;
            it.Label = label;
            it.Radius = radius;
        }

        static void Steam(GameObject parent, Vector3 pos)
        {
            GameObject go = new GameObject("steam");
            go.transform.parent = parent.transform;
            go.transform.position = pos;
            WorldFx fx = go.AddComponent<WorldFx>();
            fx.Count = 18;
            for (int i = 0; i < fx.Count; i++)
            {
                GameObject puff = Sph("puff_" + i, Vector3.zero, new Vector3(0.5f, 0.5f, 0.5f), _steam);
                puff.transform.parent = go.transform;
            }
            fx.Emitter = go.transform;
        }

        static void Pickup(GameObject parent, string itemId, Vector3 pos)
        {
            GameObject go = new GameObject("pickup_" + itemId);
            go.transform.parent = parent.transform;
            go.transform.position = pos;
            GameObject spin = new GameObject("spin");
            spin.transform.parent = go.transform;
            CoreDef cd = Cores.Get(itemId);
            Material mat = cd != null ? ProcTex.Mat("core_mat_" + itemId, cd.Color, 0.6f, 0.8f, cd.Color, 1.8f) : _neon;
            Sph("orb", Vector3.zero, new Vector3(0.5f, 0.5f, 0.5f), mat).transform.parent = spin.transform;
            Pickup p = go.AddComponent<Pickup>();
            p.ItemId = itemId;
            p.Count = 1;
            p.Spin = spin.transform;
        }

        static Color Hex(string s)
        {
            Color c;
            if (ColorUtility.TryParseHtmlString(s, out c)) return c;
            return new Color(0.6f, 0.8f, 1f);
        }
    }
}
