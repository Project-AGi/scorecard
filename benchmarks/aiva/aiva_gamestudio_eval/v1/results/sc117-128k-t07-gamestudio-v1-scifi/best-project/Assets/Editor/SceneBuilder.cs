using UnityEditor;
using UnityEngine;
using System.IO;

public class SceneBuilder{
 public static void Build(){
  EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
  RenderSettings.fog=true; RenderSettings.fogMode=FogMode.Exponential; RenderSettings.fogDensity=0.018f; RenderSettings.fogColor=new Color(0.03f,0.05f,0.08f); RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight=new Color(0.12f,0.13f,0.18f);
  var root=new GameObject("VULCAN_SPUR_VERTICAL_SLICE");
  Material steel=Mat("Dark Steel",new Color(0.16f,0.18f,0.22f),0.2f,0.85f);
  Material rust=Mat("Rust Plate",new Color(0.38f,0.18f,0.08f),0.35f,0.35f);
  Material glass=Mat("Smoked Glass",new Color(0.05f,0.22f,0.28f),0.9f,0.1f);
  Material cyan=Mat("Cyan Neon",new Color(0.05f,0.9f,1f),0.2f,0f,new Color(0.05f,0.9f,1f));
  Material amber=Mat("Amber Neon",new Color(1f,0.55f,0.08f),0.2f,0f,new Color(1f,0.55f,0.08f));
  Material magenta=Mat("Magenta Neon",new Color(1f,0.1f,0.7f),0.2f,0f,new Color(1f,0.1f,0.7f));
  Material green=Mat("Toxic Neon",new Color(0.25f,1f,0.45f),0.2f,0f,new Color(0.25f,1f,0.45f));
  var sun=new GameObject("Harsh Cold Key"); sun.AddComponent<Light>().type=LightType.Directional; sun.AddComponent<Light>().color=new Color(0.55f,0.68f,1f); sun.AddComponent<Light>().intensity=1.15f; sun.transform.rotation=Quaternion.Euler(52f,-35f,8f);
  Box(root,"Industrial Ground Plane",new Vector3(0f,0f,0f),new Vector3(90f,0.2f,90f),steel);
  Box(root,"District Asphalt",new Vector3(-20f,0.12f,0f),new Vector3(28f,0.1f,58f),Mat("Asphalt",new Color(0.08f,0.08f,0.1f),0.7f,0.1f));
  Box(root,"Refinery Factory Floor",new Vector3(22f,0.12f,12f),new Vector3(38f,0.1f,38f),rust);
  Box(root,"Slum Canal Floor",new Vector3(-18f,0.12f,-30f),new Vector3(34f,0.1f,24f),Mat("Slum Mud",new Color(0.16f,0.12f,0.08f),0.8f,0.05f));
  Building(root,new Vector3(-28f,2f,18f),new Vector3(7f,4f,14f),steel,cyan,"KETTLE GLASSworks");
  Building(root,new Vector3(-12f,2f,18f),new Vector3(8f,4f,12f),rust,amber,"SHOP");
  Building(root,new Vector3(-20f,2f,-12f),new Vector3(8f,4f,10f),steel,magenta,"HOTEL REST POD");
  var shop=Box(root,"Item Shop Interactable Zone",new Vector3(-12f,1.2f,11.5f),new Vector3(5f,2.4f,1f),glass); shop.AddComponent<ShopInteractable>();
  var inn=Box(root,"Hotel Rest Pod Interactable Zone",new Vector3(-20f,1.2f,-17f),new Vector3(5f,2.4f,1f),glass); inn.AddComponent<InnInteractable>();
  Factory(root,new Vector3(22f,0f,16f),steel,amber,green);
  Slums(root,new Vector3(-18f,0f,-30f),rust,green,magenta);
  Box(root,"Random Encounter Fog Slums",new Vector3(-18f,1f,-30f),new Vector3(28f,3f,20f),Mat("Fog Trigger",new Color(0.1f,0.2f,0.15f),0.9f,0f)).AddComponent<RandomEncounter>();
  Box(root,"Reactor Boss Threshold",new Vector3(22f,1f,25f),new Vector3(12f,3f,5f),Mat("Boss Trigger",new Color(0.4f,0.1f,0.05f),0.9f,0f)).AddComponent<BossTrigger>();
  Npc(root,"MARA VOSS",new Vector3(-4f,0f,8f),cyan,"quest");
  Npc(root,"TOMMY RIVET",new Vector3(-24f,0f,-2f),amber,"slum");
  Npc(root,"SISTER COIL",new Vector3(10f,0f,24f),green,"reactor");
  var arena=Box(root,"Battle Arena Platform",new Vector3(44f,0f,0f),new Vector3(24f,0.2f,14f),steel);
  Box(arena,"Battle Backglass",new Vector3(0f,3f,7f),new Vector3(24f,6f,0.2f),glass);
  var battleCamGo=new GameObject("Battle Fixed Camera"); battleCamGo.AddComponent<Camera>(); battleCamGo.transform.position=new Vector3(44f,5f,-10f); battleCamGo.transform.rotation=Quaternion.Euler(20f,0f,0f); battleCamGo.AddComponent<BattleCamera>();
  Pickup(root,new Vector3(-8f,0.6f,-2f),"i_gel"); Pickup(root,new Vector3(4f,0.6f,4f),"c_flux"); Pickup(root,new Vector3(18f,0.6f,8f),"i_cell"); Pickup(root,new Vector3(-14f,0.6f,-26f),"a_plate");
  var playerGo=GameObject.CreatePrimitive(PrimitiveType.Capsule); playerGo.name="Player Party Avatar"; playerGo.transform.position=new Vector3(-2f,1.1f,0f); playerGo.AddComponent<PlayerController>(); playerGo.AddComponent<CameraController>();
  var gmGo=new GameObject("GameManager"); gmGo.AddComponent<GameManager>(); Object.DontDestroyOnLoad(gmGo);
  Directory.CreateDirectory("Assets/Scenes"); EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene()); EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene(),"Assets/Scenes/Main.unity");
 }
 static Material Mat(string n,Color c,float smooth,float metal,Color? emit=null){ var m=new Material(Shader.IsSupported("Standard")?Shader.Find("Standard"):Shader.Find("Diffuse")); m.name=n; m.color=c; if(m.HasProperty("_Glossiness"))m.SetFloat("_Glossiness",smooth); if(m.HasProperty("_Metallic"))m.SetFloat("_Metallic",metal); if(emit.HasValue&&m.HasProperty("_EmissionColor")){m.EnableKeyword("_EMISSION"); m.SetColor("_EmissionColor",emit.Value);} return m; }
 static GameObject Box(Transform p,string n,Vector3 pos,Vector3 scale,Material m){ var go=GameObject.CreatePrimitive(PrimitiveType.Cube); go.name=n; go.transform.SetParent(p); go.transform.position=pos; go.transform.localScale=scale; go.GetComponent<Renderer>().material=m; return go; }
 static void Building(Transform p,Vector3 pos,Vector3 scale,Material m,Material sign,string label){ Box(p,"Building "+label,pos,scale,m); Box(p,"Neon Sign "+label,pos+new Vector3(0f,scale.y*0.35f,-scale.z*0.55f),new Vector3(scale.x*0.8f,0.7f,0.12f),sign); var t=new GameObject("Text "+label); t.transform.SetParent(p); t.transform.position=pos+new Vector3(0f,scale.y*0.35f,-scale.z*0.68f); t.AddComponent<TextMesh>().text=label; t.AddComponent<TextMesh>().characterSize=0.45f; t.AddComponent<TextMesh>().color=Color.white; }
 static void Factory(Transform p,Vector3 c,Material steel,Material amber,Material green){ for(int i=0;i<6;i++){ var tank=GameObject.CreatePrimitive(PrimitiveType.Cylinder); tank.transform.SetParent(p); tank.transform.position=c+new Vector3((i%3)*5f-5f,2f+(i/3)*2f,(i/3)*5f); tank.transform.localScale=new Vector3(2f,2f,2f); tank.GetComponent<Renderer>().material=steel; var lamp=GameObject.CreatePrimitive(PrimitiveType.Sphere); lamp.transform.SetParent(p); lamp.transform.position=tank.transform.position+new Vector3(0f,2.4f,0f); lamp.transform.localScale=Vector3.one*0.55f; lamp.GetComponent<Renderer>().material=(i%2==0?amber:green); } for(int i=0;i<10;i++){ var pipe=GameObject.CreatePrimitive(PrimitiveType.Cylinder); pipe.transform.SetParent(p); pipe.transform.position=c+new Vector3(-10f+i*2.2f,4f,10f); pipe.transform.rotation=Quaternion.Euler(0f,0f,90f); pipe.transform.localScale=new Vector3(0.35f,3f,0.35f); pipe.GetComponent<Renderer>().material=steel; } var ps=new GameObject("Steam Vent"); ps.transform.SetParent(p); ps.transform.position=c+new Vector3(0f,1f,4f); var s=ps.AddComponent<ParticleSystem>(); var main=ps.main; main.startColor=new Color(0.7f,0.8f,0.9f,0.35f); main.startSize=2f; main.startLifetime=2.5f; main.startSpeed=1.2f; ps.Stop(); }
 static void Slums(Transform p,Vector3 c,Material rust,Material green,Material magenta){ for(int i=0;i<10;i++){ var h=Box(p,"Slum Shanty "+i,c+new Vector3((i%5)*6f-12f,1.2f,(i/5)*7f),new Vector3(4f,2.4f,3f),rust); Box(h,"Neon Patch",new Vector3(0f,0.7f,-0.55f),new Vector3(1.2f,0.35f,0.08f),(i%2==0?green:magenta)); } }
 static void Npc(Transform p,string name,Vector3 pos,Material accent,string role){ var go=GameObject.CreatePrimitive(PrimitiveType.Capsule); go.name="NPC "+name; go.transform.SetParent(p); go.transform.position=pos+new Vector3(0f,1f,0f); go.GetComponent<Renderer>().material=accent; var d=go.AddComponent<NpcInteractable>(); d.speaker=name; d.role=role; }
 static void Pickup(Transform p,Vector3 pos,string id){ var go=GameObject.CreatePrimitive(PrimitiveType.Sphere); go.name="Pickup "+id; go.transform.SetParent(p); go.transform.position=pos; go.transform.localScale=Vector3.one*0.55f; go.GetComponent<Renderer>().material=Mat("Pickup "+id,new Color(0.1f,0.8f,1f),0.2f,0f,new Color(0.1f,0.8f,1f)); go.AddComponent<PickupItem>().itemId=id; }
}
