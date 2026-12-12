using UnityEngine;

/// <summary>Procedural world builder: floor, walls, lights, camera. Used by the editor SceneBuilder and by runtime bootstrap.</summary>
public static class WorldBuilder
{
    public static void Build()
    {
        BuildCamera();
        BuildLights();
        BuildFloor();
        BuildWalls();
    }

    static void BuildCamera()
    {
        if (Camera.main != null) return;
        var camGO = new GameObject("Main Camera");
        camGO.tag = "MainCamera";
        camGO.transform.position = new Vector3(0f, 12f, 0f);
        camGO.transform.rotation = Quaternion.Euler(90f, 0f, 0f);
        var cam = camGO.AddComponent<Camera>();
        cam.orthographic = true;
        cam.orthographicSize = 7f;
        cam.backgroundColor = new Color(0.02f, 0.02f, 0.05f);
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.nearClipPlane = 0.1f;
        cam.farClipPlane = 100f;
    }

    static void BuildLights()
    {
        if (FindObjectsOfType<Light>().Length > 0) return;
        var keyGO = new GameObject("Key Light");
        keyGO.transform.position = new Vector3(4f, 10f, 2f);
        var key = keyGO.AddComponent<Light>();
        key.type = LightType.Directional;
        key.intensity = 1.1f;
        key.color = new Color(0.9f, 0.95f, 1f);
        key.transform.rotation = Quaternion.Euler(50f, -30f, 0f);

        var ambGO = new GameObject("Ambient");
        ambGO.transform.position = new Vector3(0f, 5f, 0f);
        var amb = ambGO.AddComponent<Light>();
        amb.type = LightType.Point;
        amb.intensity = 0.6f;
        amb.color = new Color(0.3f, 0.5f, 1f);
        amb.range = 30f;
    }

    static void BuildFloor()
    {
        if (GameObject.Find("Arena Floor") != null) return;
        var floorGO = new GameObject("Arena Floor");
        var filter = floorGO.AddComponent<MeshFilter>();
        filter.sharedMesh = CreatePlane(24f, 24f);
        var rend = floorGO.AddComponent<MeshRenderer>();
        var mat = new Material(Shader.Find("Universal Render Pipeline/Lit"));
        if (mat == null) mat = new Material(Shader.Find("Standard"));
        mat.SetTexture("_BaseMap", TextureFactory.ArenaFloor(256));
        mat.SetTexture("_MainTex", TextureFactory.ArenaFloor(256));
        mat.SetFloat("_Smoothness", 0.2f);
        mat.SetFloat("_Glossiness", 0.2f);
        rend.sharedMaterial = mat;
        floorGO.AddComponent<BoxCollider>();
        floorGO.transform.position = new Vector3(0f, -0.05f, 0f);
        floorGO.transform.rotation = Quaternion.Euler(90f, 0f, 0f);
    }

    static void BuildWalls()
    {
        if (GameObject.Find("Arena Walls") != null) return;
        float half = 12f, thick = 0.5f, height = 0.6f;
        var mat = new Material(Shader.Find("Universal Render Pipeline/Lit"));
        if (mat == null) mat = new Material(Shader.Find("Standard"));
        mat.SetColor("_BaseColor", new Color(0.1f, 0.9f, 1f));
        mat.SetColor("_EmissionColor", new Color(0.1f, 0.9f, 1f) * 2f);
        mat.SetFloat("_Smoothness", 0.8f);

        var walls = new GameObject("Arena Walls");
        AddWall(walls.transform, new Vector3(0f, 0.3f, half), new Vector3(half * 2f, height, thick), mat);
        AddWall(walls.transform, new Vector3(0f, 0.3f, -half), new Vector3(half * 2f, height, thick), mat);
        AddWall(walls.transform, new Vector3(half, 0.3f, 0f), new Vector3(thick, height, half * 2f), mat);
        AddWall(walls.transform, new Vector3(-half, 0.3f, 0f), new Vector3(thick, height, half * 2f), mat);
    }

    static void AddWall(Transform parent, Vector3 pos, Vector3 size, Material mat)
    {
        var go = new GameObject("Wall");
        go.transform.SetParent(parent);
        go.transform.position = pos;
        var filter = go.AddComponent<MeshFilter>();
        filter.sharedMesh = CreateBox(size.x, size.y, size.z);
        var rend = go.AddComponent<MeshRenderer>();
        rend.sharedMaterial = mat;
        go.AddComponent<BoxCollider>();
    }

    static Mesh CreatePlane(float w, float h)
    {
        var mesh = new Mesh();
        mesh.name = "Plane";
        mesh.vertices = new Vector3[]
        {
            new Vector3(-w / 2f, 0f, -h / 2f),
            new Vector3( w / 2f, 0f, -h / 2f),
            new Vector3( w / 2f, 0f,  h / 2f),
            new Vector3(-w / 2f, 0f,  h / 2f)
        };
        mesh.uv = new Vector2[] { new Vector2(0,0), new Vector2(1,0), new Vector2(1,1), new Vector2(0,1) };
        mesh.triangles = new int[] { 0, 2, 1, 0, 3, 2 };
        mesh.RecalculateNormals();
        mesh.RecalculateBounds();
        return mesh;
    }

    static Mesh CreateBox(float w, float h, float d)
    {
        var mesh = new Mesh();
        mesh.name = "Box";
        float hw = w / 2f, hh = h / 2f, hd = d / 2f;
        mesh.vertices = new Vector3[]
        {
            new Vector3(-hw,-hh,-hd), new Vector3( hw,-hh,-hd), new Vector3( hw, hh,-hd), new Vector3(-hw, hh,-hd),
            new Vector3(-hw,-hh, hd), new Vector3( hw,-hh, hd), new Vector3( hw, hh, hd), new Vector3(-hw, hh, hd)
        };
        mesh.triangles = new int[]
        {
            0,2,1, 0,3,2,
            4,5,6, 4,6,7,
            0,1,5, 0,5,4,
            2,3,7, 2,7,6,
            0,4,7, 0,7,3,
            1,2,6, 1,6,5
        };
        mesh.RecalculateNormals();
        mesh.RecalculateBounds();
        return mesh;
    }
}
