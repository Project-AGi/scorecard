"""Static compile screen for GameStudio csharp_syntax_sanity.

Catches three observed compile-fail classes that scored near/full static
marks: undefined types (Neon Drift 16/19, six missing types), invalid
KeyCode members and missing manifest modules (Hollow Chord 19/19:
KeyCode.Enter + JsonUtility without com.unity.modules.jsonserialize;
SLAGFALL same manifest gap). Static screen, not a compiler; Unity gate
remains ground truth. Findings are named in pass feedback.
"""
import json
import re

ALLOWLIST = {
    # UnityEngine core
    "MonoBehaviour", "GameObject", "Transform", "RectTransform", "Component",
    "Behaviour", "Object", "ScriptableObject", "Vector2", "Vector3",
    "Vector4", "Quaternion", "Color", "Color32", "Rect", "Bounds",
    "Matrix4x4", "Mathf", "Time", "Input", "KeyCode", "Camera", "Light",
    "Renderer", "MeshRenderer", "SpriteRenderer", "Mesh", "MeshFilter",
    "Material", "Shader", "Texture", "Texture2D", "Sprite", "AudioSource",
    "AudioClip", "AudioListener", "Rigidbody", "Rigidbody2D", "Collider",
    "Collider2D", "BoxCollider", "SphereCollider", "CapsuleCollider",
    "BoxCollider2D", "CircleCollider2D", "CharacterController", "Animator",
    "Animation", "AnimationClip", "ParticleSystem", "Canvas", "CanvasGroup",
    "CanvasScaler", "GraphicRaycaster", "RectTransformUtility", "Screen",
    "Application", "Debug", "Random", "PlayerPrefs", "SceneManager",
    "Scene", "AsyncOperation", "Resources", "Physics", "Physics2D",
    "RaycastHit", "RaycastHit2D", "Ray", "LayerMask", "PrimitiveType",
    "RenderTexture", "Font", "TextAsset", "WaitForSeconds", "Coroutine",
    "YieldInstruction", "SerializeField", "Header", "Tooltip", "Range",
    "RequireComponent", "AddComponentMenu", "MenuItem", "EditorUtility",
    "AssetDatabase", "EditorSceneManager", "BuildPipeline", "Gizmos",
    "Handles", "Selection", "Undo", "PrefabUtility", "GUI", "GUILayout",
    "Event", "EventSystem", "StandaloneInputModule", "Graphic", "Image",
    "Text", "Button", "Slider", "Toggle", "InputField", "ScrollRect",
    "GridLayoutGroup", "HorizontalLayoutGroup", "VerticalLayoutGroup",
    "LayoutElement", "ContentSizeFitter", "Mask", "Outline", "Shadow",
    "TMP_Text", "TextMeshProUGUI", "TextMeshPro", "NavMeshAgent",
    "NavMesh", "Terrain", "Tree", "Skybox", "Flare", "LineRenderer",
    "TrailRenderer", "SkinnedMeshRenderer", "Cloth", "Joint",
    "FixedJoint", "HingeJoint", "SpringJoint", "ConstantForce",
    "WheelCollider", "TerrainCollider", "MeshCollider", "CapsuleCollider2D",
    "PolygonCollider2D", "EdgeCollider2D", "CompositeCollider2D",
    "Effector2D", "AreaEffector2D", "PointEffector2D", "PlatformEffector2D",
    "SurfaceEffector2D", "BuoyancyEffector2D", "DistanceJoint2D",
    "FixedJoint2D", "HingeJoint2D", "RelativeJoint2D", "SliderJoint2D",
    "SpringJoint2D", "TargetJoint2D", "WheelJoint2D", "FrictionJoint2D",
    "Tilemap", "Tile", "TileBase", "Grid", "SpriteMask", "SortingGroup",
    "Light2D", "Volume", "VolumeProfile", "PostProcessVolume",
    "CinemachineVirtualCamera", "CinemachineBrain", "DOTween", "Tween",
    "Sequence", "Ease", "LoopType", "PathType", "UpdateType",
    # System / BCL
    "System", "UnityEngine", "String", "Object", "Boolean", "Byte", "SByte", "Char", "Decimal",
    "Double", "Single", "Int16", "Int32", "Int64", "UInt16", "UInt32",
    "UInt64", "DateTime", "TimeSpan", "Guid", "Exception", "Action",
    "Func", "Predicate", "Comparison", "Converter", "EventHandler",
    "List", "Dictionary", "HashSet", "Queue", "Stack", "LinkedList",
    "SortedList", "SortedDictionary", "SortedSet", "IEnumerable",
    "IEnumerator", "ICollection", "IList", "IDictionary", "ISet",
    "IComparable", "IEquatable", "IDisposable", "ICloneable", "IComparer",
    "IEqualityComparer", "Nullable", "Tuple", "ValueTuple", "KeyValuePair",
    "Array", "Math", "Convert", "Console", "Environment", "Type",
    "StringBuilder", "Regex", "Match", "MatchCollection", "Group",
    "File", "Directory", "Path", "Stream", "StreamReader", "StreamWriter",
    "MemoryStream", "BinaryReader", "BinaryWriter", "JsonUtility",
    "Serializable", "NonSerialized", "Obsolete", "Attribute",
    "IEnumerator", "IEnumerable", "Task", "Thread", "CancellationToken",
    "Random", "BitConverter", "Encoding", "CultureInfo", "NumberStyles",
    "StringComparison", "StringSplitOptions", "DayOfWeek", "DateTimeKind",
    "SeekOrigin", "FileMode", "FileAccess", "FileShare", "SearchOption",
    # Common attributes / misc PascalCase that appear in type position
    "SerializeField", "HideInInspector", "ExecuteInEditMode",
    "ExecuteAlways", "DisallowMultipleComponent", "SelectionBase",
    "CreateAssetMenu", "ContextMenu", "ContextMenuItem", "Delayed",
    "Multiline", "TextArea", "ColorUsage", "GradientUsage", "Space",
    "Min", "FormerlySerializedAs", "HeaderAttribute",
    # Unity enums / nested types used as Type.Member
    "LightType", "LightShadows", "FogMode", "PrimitiveType",
    "CameraClearFlags", "RenderMode", "TouchPhase",
    "RigidbodyConstraints", "RigidbodyConstraints2D", "ForceMode",
    "ForceMode2D", "CollisionDetectionMode", "CollisionDetectionMode2D",
    "TextAnchor", "FontStyle", "WrapMode", "FilterMode",
    "TextureWrapMode", "CursorLockMode", "Space", "SendMessageOptions",
    "LoadSceneMode", "AmbientMode", "ShadowResolution", "QualitySettings",
    "AudioRolloffMode", "ParticleSystemSimulationSpace", "GradientMode",
    "SpriteDrawMode", "TileFlags", "CanvasUpdate", "RenderTextureFormat",
}

DEFINED_RE = re.compile(
    r"\b(?:class|struct|enum|interface|record|delegate)\s+([A-Z]\w*)")
# Type-position reference patterns
REF_PATTERNS = (
    re.compile(r"\bnew\s+([A-Z]\w*)\s*[({<]"),                 # new X(
    re.compile(r"\b(?:GetComponent|AddComponent|GetComponentInChildren|"
               r"GetComponentInParent|FindObjectOfType|FindObjectsOfType|"
               r"FindFirstObjectByType|FindAnyObjectByType|"
               r"GetComponents|GetComponentsInChildren|"
               r"GetComponentsInParent)\s*<\s*([A-Z]\w*)"),
    re.compile(r"\btypeof\s*\(\s*([A-Z]\w*)"),
    re.compile(r"(?<![\w.])([A-Z]\w*)\s*\.\s*[A-Z]\w*\s*\("),  # X.Static(
    re.compile(r"(?<![\w.])([A-Z]\w*)\s*\.\s*[A-Z]\w*(?!\s*\()"),  # X.Member
    re.compile(r":\s*([A-Z]\w*)\s*(?:,|\{)"),                  # base / iface
    re.compile(r"\(\s*([A-Z]\w*)\s*\)\s*\w"),                  # cast (X)name
    # field / property / local declaration: [mods] Type name [=;({]
    re.compile(r"^\s*(?:public|private|protected|internal|static|readonly|"
               r"const|volatile|sealed|override|virtual|abstract|new|"
               r"extern|unsafe|partial|\[.*?\])*\s*"
               r"([A-Z]\w*)(?:\s*<[^;{}()]*>)?(?:\s*\[\])?\s+"
               r"[A-Za-z_]\w*\s*(?:=|;|\{|\(|=>)", re.M),
    # parameter: (Type name, / , Type name)
    re.compile(r"[(,]\s*(?:ref\s+|out\s+|in\s+|params\s+)?"
               r"([A-Z]\w*)(?:\s*<[^;{}()]*>)?(?:\s*\[\])?\s+"
               r"[A-Za-z_]\w*\s*(?=[,)])"),
    # generic argument anywhere: <X> / <X, / , X>
    re.compile(r"<\s*([A-Z]\w*)\s*(?:,|>)"),
    re.compile(r",\s*([A-Z]\w*)\s*>"),
    # return type: [mods] Type MethodName(
    re.compile(r"^\s*(?:public|private|protected|internal|static|sealed|"
               r"override|virtual|abstract|async|extern|unsafe|partial)*\s*"
               r"([A-Z]\w*)(?:\s*<[^;{}()]*>)?(?:\s*\[\])?\s+"
               r"[A-Z]\w*\s*\(", re.M),
)


def _strip(src: str) -> str:
    src = re.sub(r'@"(?:[^"]|"")*"', '""', src)          # verbatim strings
    src = re.sub(r'\$?"(?:\\.|[^"\\])*"', '""', src)      # strings
    src = re.sub(r"'(?:\\.|[^'\\])'", "''", src)          # char literals
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)       # block comments
    src = re.sub(r"//.*", "", src)                        # line comments
    src = re.sub(r"^\s*using\s+[\w.]+(?:\s*=\s*[\w.]+)?\s*;", "", src,
                 flags=re.M)                              # using directives
    src = re.sub(r"^\s*namespace\s+[\w.]+\s*\{?", "", src, flags=re.M)
    return src


def undefined_types(cs_files: dict) -> list:
    """cs_files: {path: source}. Returns sorted undefined type names."""
    defined, referenced, members = set(), set(), set()
    for src in cs_files.values():
        clean = _strip(src)
        defined.update(DEFINED_RE.findall(clean))
        # Own members (fields/properties/methods/events) used as Name.Member
        # or bare are not missing types.
        members.update(re.findall(
            r"\b(?:public|private|protected|internal|static|readonly|const|"
            r"virtual|override|abstract|sealed|event)\s+(?:[\w<>\[\],.?]+\s+)?"
            r"([A-Z]\w*)\s*(?:=|;|\{|\(|=>)", clean))
        for pat in REF_PATTERNS:
            referenced.update(pat.findall(clean))
    return sorted(referenced - defined - members - ALLOWLIST)


def check_no_undefined_types(cs_files: dict) -> bool:
    return not undefined_types(cs_files)


# Hallucinated KeyCode members -> real member (None = no single fix).
INVALID_KEYCODES = {
    "Enter": "Return",
    "BackSpace": "Backspace",
    "Esc": "Escape",
    "Ctrl": "LeftControl",
    "Control": "LeftControl",
    "Shift": "LeftShift",
    "Alt": "LeftAlt",
    "Spacebar": "Space",
    "ArrowUp": "UpArrow",
    "ArrowDown": "DownArrow",
    "ArrowLeft": "LeftArrow",
    "ArrowRight": "RightArrow",
    "Del": "Delete",
    "Ins": "Insert",
    "PgUp": "PageUp",
    "PgDn": "PageDown",
    "Caps": "CapsLock",
    "NumLock": "Numlock",
    "PrintScreen": "Print",
    "Win": "LeftWindows",
    "Cmd": "LeftCommand",
    "Command": "LeftCommand",
}

# Trigger (regex on stripped source) -> required manifest dependency.
MODULE_REQUIREMENTS = (
    (r"\bJsonUtility\b", "com.unity.modules.jsonserialize"),
    (r"using\s+UnityEngine\.UI\s*;", "com.unity.ugui"),
    (r"using\s+TMPro\s*;|\bTextMeshProUGUI\b|\bTMP_Text\b",
     "com.unity.textmeshpro"),
    (r"using\s+UnityEngine\.Tilemaps\s*;", "com.unity.modules.tilemap"),
    (r"using\s+UnityEngine\.AI\s*;|\bNavMeshAgent\b",
     "com.unity.modules.ai"),
    (r"\bVideoPlayer\b", "com.unity.modules.video"),
)

KEYCODE_RE = re.compile(r"\bKeyCode\.([A-Za-z]\w*)")


def invalid_keycode_members(cs_files: dict) -> list:
    """['KeyCode.Enter (use KeyCode.Return)', ...] sorted, deduped."""
    found = set()
    for src in cs_files.values():
        for name in KEYCODE_RE.findall(_strip(src)):
            if name in INVALID_KEYCODES:
                fix = INVALID_KEYCODES[name]
                found.add(f"KeyCode.{name}" +
                          (f" (use KeyCode.{fix})" if fix else ""))
    return sorted(found)


def missing_manifest_modules(cs_files: dict, manifest_text) -> list:
    """Packages the code needs but manifest.json does not declare.

    manifest_text: contents of Packages/manifest.json, or None if the
    file is absent (then every triggered requirement is missing).
    Unparseable manifest -> treat as declaring nothing; the existing
    packages_manifest check only verifies existence, so a broken JSON
    manifest is itself a compile-adjacent failure worth surfacing here.
    """
    declared = set()
    if manifest_text:
        try:
            declared = set(json.loads(manifest_text)
                           .get("dependencies", {}))
        except (ValueError, AttributeError):
            declared = set()
    blob = "\n".join(_strip(s) for s in cs_files.values())
    # using-directives are stripped by _strip; check raw sources for those.
    raw = "\n".join(cs_files.values())
    missing = []
    for pattern, package in MODULE_REQUIREMENTS:
        if package in declared:
            continue
        if re.search(pattern, blob) or re.search(pattern, raw):
            missing.append(package)
    return sorted(missing)


def compile_screen(cs_files: dict, manifest_text=None) -> dict:
    """All static compile-fail findings, by class. Empty lists = clean."""
    return {
        "undefined_types": undefined_types(cs_files),
        "invalid_keycode_members": invalid_keycode_members(cs_files),
        "missing_manifest_modules": missing_manifest_modules(
            cs_files, manifest_text),
    }


def compile_screen_ok(cs_files: dict, manifest_text=None) -> bool:
    return not any(compile_screen(cs_files, manifest_text).values())
