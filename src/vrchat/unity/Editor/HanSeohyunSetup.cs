// 한서현 VRChat 아바타를 자동으로 조립하는 에디터 스크립트.
//   메뉴 HanSeohyun > 1. 아바타 만들기        : 임포트 설정, lilToon 머티리얼, 메뉴, 물리, 프리팹까지 전부 만듦
//   메뉴 HanSeohyun > 2. 배포용 패키지 내보내기 : 받는 사람이 바로 쓸 수 있는 .unitypackage (이 스크립트는 빠짐)
// 필요한 것: VRChat SDK - Avatars (3.7 이상), lilToon (2.4.1 기준). 숫자는 전부 같은 폴더의 setup.json 에 있음.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;
#if VRC_SDK_VRCSDK3
using VRC.Dynamics;
using VRC.SDK3.Avatars.Components;
using VRC.SDK3.Avatars.ScriptableObjects;
using VRC.SDK3.Dynamics.Constraint.Components;
using VRC.SDK3.Dynamics.PhysBone.Components;
using Control = VRC.SDK3.Avatars.ScriptableObjects.VRCExpressionsMenu.Control;
using Tracking = VRC.SDKBase.VRC_AnimatorTrackingControl.TrackingType;
#endif

namespace HanSeohyun
{
    public static class HanSeohyunSetup
    {
        const string Home = "Assets/HanSeohyun", Fbx = Home + "/Model/HanSeohyun.fbx", PrefabPath = Home + "/HanSeohyun.prefab", Title = "한서현";

        [Serializable] class Mat { public string name, tex; public float[] shade, line; public float border, blur, width; public bool twoSided, lines, normal, vertexWidth; }
        [Serializable] class Tex { public string name; public int size; public bool alpha; }
        [Serializable] class Col { public string name, bone; public float[] pos, dir; public float radius, height; }
        [Serializable] class Phys { public string root; public float pull, spring, gravity, falloff, immobile, angle, radius, squish; public bool touch; public string[] colliders; }
        [Serializable] class Con { public string bone, source; public float weight; public bool twist; }
        [Serializable] class Hum { public string bone, human; }
        [Serializable] class Face { public string name, shape; public int id, gesture; public bool eyes, mouth; }
        [Serializable] class Data { public string version; public Mat[] materials; public Tex[] textures; public Col[] colliders; public Phys[] physbones; public Con[] constraints; public Hum[] human; public Face[] faces; public string[] visemes; public float[] view; public float lookSide, lookUp, lookDown; }

#pragma warning disable 0169
        static Data D;
#pragma warning restore 0169
        static Vector3 V(float[] a) => new Vector3(a[0], a[1], a[2]);
        static Color C(float[] a) => new Color(a[0], a[1], a[2], 1);
        static void Folder(string p) { if (!AssetDatabase.IsValidFolder(p)) AssetDatabase.CreateFolder(Path.GetDirectoryName(p).Replace('\\', '/'), Path.GetFileName(p)); }
        static void Fail(string m) => throw new Exception(m);

        // 이미 있는 파일은 지우지 않고 내용만 바꿔서, 다시 만들어도 연결(GUID)이 끊어지지 않게 함
        static T Keep<T>(string path, T fresh) where T : UnityEngine.Object
        {
            var old = AssetDatabase.LoadAssetAtPath<T>(path);
            if (old == null) { AssetDatabase.CreateAsset(fresh, path); return fresh; }
            var n = old.name; EditorUtility.CopySerialized(fresh, old); old.name = n; EditorUtility.SetDirty(old); UnityEngine.Object.DestroyImmediate(fresh); return old;
        }

#if !VRC_SDK_VRCSDK3
        [MenuItem("HanSeohyun/1. 아바타 만들기")]
        static void NeedSdk() => EditorUtility.DisplayDialog(Title, "VRChat SDK (Avatars)가 이 프로젝트에 없어.\n\nVRChat Creator Companion에서 Avatar 프로젝트를 만든 다음 다시 가져와 줘.", "확인");
        public static void BuildBatch() => throw new Exception("VRChat SDK (Avatars) is not in this project.");
#else
        [MenuItem("HanSeohyun/1. 아바타 만들기")]
        static void Build()
        {
            if (File.Exists(PrefabPath) && !EditorUtility.DisplayDialog(Title, "이미 만든 아바타가 있어. 다시 만들면 머티리얼과 프리팹에서 직접 고친 값이 처음 값으로 돌아가.\n\n다시 만들까?", "다시 만들기", "취소")) return;
            try { var log = BuildAll(); EditorUtility.DisplayDialog(Title, "다 됐어!\n\n" + log + "\n\n씬에 있는 HanSeohyun을 고른 다음, VRChat SDK 창에서 업로드하면 돼.", "확인"); }
            catch (Exception e) { Debug.LogException(e); EditorUtility.DisplayDialog(Title, "만드는 중에 멈췄어.\n\n" + e.Message + "\n\nConsole 창의 빨간 줄을 캡처해 두면 원인을 찾을 수 있어.", "확인"); }
            finally { EditorUtility.ClearProgressBar(); }
        }
        // 창을 띄우지 않고 명령어로 돌릴 때:  Unity -batchmode -quit -projectPath ... -executeMethod HanSeohyun.HanSeohyunSetup.BuildBatch   (실패하면 종료 코드가 0이 아님)
        public static void BuildBatch()
        {
            var scene = UnityEditor.SceneManagement.EditorSceneManager.NewScene(UnityEditor.SceneManagement.NewSceneSetup.DefaultGameObjects, UnityEditor.SceneManagement.NewSceneMode.Single);
            Debug.Log("[HanSeohyun] BUILD OK  " + BuildAll()); UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene, "Assets/HanSeohyun_Scene.unity");
        }
        static string BuildAll()
        {
            D = JsonUtility.FromJson<Data>(File.ReadAllText(Home + "/Editor/setup.json"));
            if (Shader.Find("lilToon") == null) Fail("lilToon 셰이더가 없어. Creator Companion이나 lilToon 배포 페이지에서 lilToon을 먼저 설치해 줘.");
            foreach (var f in new[] { "Materials", "Animation", "Menu" }) Folder(Home + "/" + f);
            Step("텍스처", .1f); Textures();
            Step("머티리얼", .25f); var mats = Materials();
            Step("모델", .4f); Model(mats);
            Step("표정과 메뉴", .65f); var fx = Fx(); var prm = Parameters(); var menu = Menu(prm);
            Step("프리팹", .85f); var log = Prefab(fx, prm, menu);
            AssetDatabase.SaveAssets(); Debug.Log("[한서현] " + log); return log;
        }
        static void Step(string what, float at) { if (!Application.isBatchMode) EditorUtility.DisplayProgressBar(Title, what + " 준비 중…", at); }

        // ---------------------------------------------------------------- 텍스처
        static void Textures()
        {
            foreach (var t in D.textures)
            {
                var path = Home + "/Textures/" + t.name + ".png"; var i = AssetImporter.GetAtPath(path) as TextureImporter; if (i == null) Fail(path + " 파일이 없어.");
                bool n = t.name.EndsWith("_normal");
                i.textureType = n ? TextureImporterType.NormalMap : TextureImporterType.Default; i.sRGBTexture = !n; i.alphaIsTransparency = t.alpha; i.alphaSource = t.alpha ? TextureImporterAlphaSource.FromInput : TextureImporterAlphaSource.None;
                i.mipmapEnabled = true; i.streamingMipmaps = true; i.maxTextureSize = t.size; i.textureCompression = TextureImporterCompression.CompressedHQ; i.crunchedCompression = false; i.wrapMode = TextureWrapMode.Clamp; i.anisoLevel = 4; i.SaveAndReimport();
            }
        }
        static Texture2D Pic(string n) => AssetDatabase.LoadAssetAtPath<Texture2D>(Home + "/Textures/" + n + ".png");

        // ---------------------------------------------------------------- 머티리얼 (lilToon)
        static Dictionary<string, Material> Materials()
        {
            var r = new Dictionary<string, Material>();
            foreach (var m in D.materials)
            {
                var shader = Shader.Find(m.lines ? "Hidden/lilToonTransparent" : m.width > 0 ? "Hidden/lilToonOutline" : "lilToon"); if (shader == null) Fail("lilToon 셰이더를 못 찾았어. lilToon을 다시 설치해 줘.");
                var x = new Material(shader) { name = m.name }; var tex = Pic(m.tex + "_albedo");
                x.SetTexture("_MainTex", tex); x.SetColor("_Color", Color.white); x.SetFloat("_Cull", m.twoSided || m.lines ? 0 : 2); x.SetFloat("_FlipNormal", m.twoSided ? 1 : 0);
                x.SetFloat("_LightMinLimit", .05f); x.SetFloat("_LightMaxLimit", 1); x.SetFloat("_AsUnlit", 0);
                x.SetFloat("_UseShadow", m.lines ? 0 : 1); x.SetFloat("_ShadowStrength", 1); x.SetColor("_ShadowColor", C(m.shade)); x.SetFloat("_ShadowBorder", m.border); x.SetFloat("_ShadowBlur", m.blur); x.SetFloat("_ShadowReceive", 0);
                x.SetColor("_Shadow2ndColor", new Color(1, 1, 1, 0)); x.SetColor("_Shadow3rdColor", new Color(1, 1, 1, 0)); x.SetFloat("_ShadowBorderRange", 0); x.SetFloat("_ShadowMainStrength", 0); x.SetFloat("_ShadowEnvStrength", 0);
                if (m.normal) { x.SetFloat("_UseBumpMap", 1); x.SetTexture("_BumpMap", Pic(m.tex + "_normal")); x.SetFloat("_BumpScale", 1); }
                if (m.width > 0)
                {
                    x.SetFloat("_UseOutline", 1); x.SetFloat("_OutlineWidth", m.width); x.SetColor("_OutlineColor", C(m.line)); x.SetFloat("_OutlineFixWidth", .5f); x.SetFloat("_OutlineEnableLighting", 1);
                    if (m.vertexWidth) { x.SetFloat("_OutlineVertexR2Width", 1); x.SetFloat("_OutlineDeleteMesh", 1); }   // 소매가 접히는 곳은 외곽선 없음
                }
                if (m.lines) { x.SetFloat("_TransparentMode", 2); x.SetFloat("_Cutoff", .001f); x.SetFloat("_SrcBlend", 1); x.SetFloat("_DstBlend", 10); x.SetFloat("_AlphaToMask", 0); x.SetFloat("_ZWrite", 0); }
                r[m.name] = Keep(Home + "/Materials/" + m.name + ".mat", x);
            }
            return r;
        }

        // ---------------------------------------------------------------- 모델 (휴머노이드)
        static void Model(Dictionary<string, Material> mats)
        {
            var i = AssetImporter.GetAtPath(Fbx) as ModelImporter; if (i == null) Fail(Fbx + " 파일이 없어.");
            i.globalScale = 1; i.useFileScale = true; i.importBlendShapes = true; i.importBlendShapeNormals = ModelImporterNormals.None; i.importNormals = ModelImporterNormals.Import; i.importTangents = ModelImporterTangents.CalculateMikk;
            i.importVisibility = false; i.importCameras = false; i.importLights = false; i.isReadable = true; i.meshCompression = ModelImporterMeshCompression.Off; i.importAnimation = false; i.materialImportMode = ModelImporterMaterialImportMode.ImportStandard; i.materialLocation = ModelImporterMaterialLocation.InPrefab;
            foreach (var m in mats) i.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), m.Key), m.Value);
            i.animationType = ModelImporterAnimationType.Human; i.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel; i.SaveAndReimport();
            // 유니티가 짐작한 뼈 연결 대신 정해 둔 연결을 씀
            var h = i.humanDescription; var go = AssetDatabase.LoadAssetAtPath<GameObject>(Fbx);
            if (h.skeleton == null || h.skeleton.Length == 0) h.skeleton = go.GetComponentsInChildren<Transform>(true).Select(t => new SkeletonBone { name = t == go.transform ? go.name + "(Clone)" : t.name, position = t.localPosition, rotation = t.localRotation, scale = t.localScale }).ToArray();
            h.human = D.human.Select(b => new HumanBone { boneName = b.bone, humanName = b.human, limit = new HumanLimit { useDefaultValues = true } }).ToArray(); i.humanDescription = h; i.SaveAndReimport();
            var a = AssetDatabase.LoadAllAssetsAtPath(Fbx).OfType<Avatar>().FirstOrDefault(); if (a == null || !a.isValid || !a.isHuman) Fail("휴머노이드 뼈 연결에 실패했어. HanSeohyun.fbx를 골라 Rig 탭의 오류 문구를 확인해 줘.");
        }

        // ---------------------------------------------------------------- 애니메이터 (FX, Write Defaults 끔)
        static AnimationClip Clip(string name, params (string path, Type type, string prop, float value)[] keys)
        {
            var c = new AnimationClip { name = name, frameRate = 60 };
            foreach (var k in keys) AnimationUtility.SetEditorCurve(c, EditorCurveBinding.FloatCurve(k.path, k.type, k.prop), AnimationCurve.Constant(0, 1 / 60f, k.value));
            return Keep(Home + "/Animation/" + name + ".anim", c);
        }
        static (string, Type, string, float) Shape(string mesh, string shape, float v) => (mesh, typeof(SkinnedMeshRenderer), "blendShape." + shape, v);
        static (string, Type, string, float) Active(string mesh, bool on) => (mesh, typeof(GameObject), "m_IsActive", on ? 1 : 0);
        static AnimatorStateMachine Layer(AnimatorController c, string name)
        {
            var m = new AnimatorStateMachine { name = name, hideFlags = HideFlags.HideInHierarchy }; AssetDatabase.AddObjectToAsset(m, c);
            c.AddLayer(new AnimatorControllerLayer { name = name, defaultWeight = 1, stateMachine = m }); return m;
        }
        static AnimatorState State(AnimatorStateMachine m, string name, Motion clip, float x, float y) { var s = m.AddState(name, new Vector3(x, y)); s.motion = clip; s.writeDefaultValues = false; return s; }
        static AnimatorStateTransition Quick(AnimatorStateTransition t, float time) { t.hasExitTime = false; t.exitTime = 0; t.hasFixedDuration = true; t.duration = time; t.canTransitionToSelf = false; return t; }
        static void Switch(AnimatorController c, string layer, string param, bool start, AnimationClip on, AnimationClip off, float time)
        {
            var m = Layer(c, layer); var a = State(m, "On", on, 300, 60); var b = State(m, "Off", off, 300, 160); m.defaultState = start ? a : b;
            Quick(b.AddTransition(a), time).AddCondition(AnimatorConditionMode.If, 0, param); Quick(a.AddTransition(b), time).AddCondition(AnimatorConditionMode.IfNot, 0, param);
        }
        static AnimatorController Fx()
        {
            var path = Home + "/Animation/HanSeohyun_FX.controller"; var c = AssetDatabase.LoadAssetAtPath<AnimatorController>(path);
            if (c == null) c = AnimatorController.CreateAnimatorControllerAtPath(path);
            c.layers = new AnimatorControllerLayer[0]; c.parameters = new AnimatorControllerParameter[0];
            foreach (var o in AssetDatabase.LoadAllAssetsAtPath(path)) if (o != null && o != c) UnityEngine.Object.DestroyImmediate(o, true);
            void P(string n, AnimatorControllerParameterType t, bool b = false) { c.AddParameter(n, t); var all = c.parameters; all[all.Length - 1].defaultBool = b; c.parameters = all; }
            P("GestureLeft", AnimatorControllerParameterType.Int); P("GestureRight", AnimatorControllerParameterType.Int); P("Seated", AnimatorControllerParameterType.Bool);
            P("Face", AnimatorControllerParameterType.Int); P("GestureFace", AnimatorControllerParameterType.Bool, true); P("Hoodie", AnimatorControllerParameterType.Bool, true); P("Shorts", AnimatorControllerParameterType.Bool, true);
            var empty = Clip("Empty", ("_none", typeof(GameObject), "m_IsActive", 0));
            State(Layer(c, "Base"), "Empty", empty, 300, 60);

            // 1번 레이어: 표정. MMD 월드가 1, 2번 레이어를 꺼 주므로 춤 표정과 안 싸움
            var f = Layer(c, "Face"); (string, Type, string, float)[] Only(string shape) => D.faces.Select(q => Shape("Body", q.shape, q.shape == shape ? 100 : 0)).ToArray();
            AnimatorState Add(string name, string shape, bool eyes, bool mouth, float y)
            {
                var s = State(f, name, Clip("Face_" + name, Only(shape)), 340, y); var t = s.AddStateMachineBehaviour<VRCAnimatorTrackingControl>();
                t.trackingEyes = eyes ? Tracking.Animation : Tracking.Tracking; t.trackingMouth = mouth ? Tracking.Animation : Tracking.Tracking; return s;
            }
            void Go(AnimatorState s, params (AnimatorConditionMode mode, float v, string p)[] w) { var t = Quick(f.AddAnyStateTransition(s), .1f); foreach (var k in w) t.AddCondition(k.mode, k.v, k.p); }
            const AnimatorConditionMode Is = AnimatorConditionMode.Equals, Yes = AnimatorConditionMode.If, No = AnimatorConditionMode.IfNot;
            var n0 = Add("Neutral", "", false, false, 0); f.defaultState = n0;
            Go(n0, (Is, 0, "Face"), (No, 0, "GestureFace")); Go(n0, (Is, 0, "Face"), (Is, 0, "GestureRight"), (Is, 0, "GestureLeft"));
            for (int k = 0; k < D.faces.Length; k++)
            {
                var q = D.faces[k]; var s = Add(q.name, q.shape, q.eyes, q.mouth, 70 * (k + 1)); Go(s, (Is, q.id, "Face"));
                if (q.gesture > 0) { Go(s, (Is, 0, "Face"), (Yes, 0, "GestureFace"), (Is, q.gesture, "GestureRight")); Go(s, (Is, 0, "Face"), (Yes, 0, "GestureFace"), (Is, 0, "GestureRight"), (Is, q.gesture, "GestureLeft")); }
            }
            State(Layer(c, "MMD (비워 둠)"), "Empty", empty, 300, 60);

            // 3번부터: 옷. 벗으면 속옷이 자동으로 나오고, 옷 밑으로 눌러 뒀던 몸과 머리카락이 제자리로 돌아옴
            Switch(c, "Hoodie", "Hoodie", true, Clip("Hoodie_On", Hoodie(true)), Clip("Hoodie_Off", Hoodie(false)), 0);
            Switch(c, "Shorts", "Shorts", true, Clip("Shorts_On", Shorts(true)), Clip("Shorts_Off", Shorts(false)), 0);
            Switch(c, "Sit", "Seated", false, Clip("Hem_Up", Shape("Hoodie", "HemUp_L", 100), Shape("Hoodie", "HemUp_R", 100)), Clip("Hem_Down", Shape("Hoodie", "HemUp_L", 0), Shape("Hoodie", "HemUp_R", 0)), .15f);
            EditorUtility.SetDirty(c); return c;
        }
        static (string, Type, string, float)[] Hoodie(bool on) => new[] { Active("Hoodie", on), Active("Bra", !on), Shape("Body_base", "Shrink_Hoodie", on ? 100 : 0), Shape("Shorts", "Shrink_Hoodie", on ? 100 : 0), Shape("Hair", "HoodieOff", on ? 0 : 100) };
        static (string, Type, string, float)[] Shorts(bool on) => new[] { Active("Shorts", on), Active("Panty", !on), Shape("Body_base", "Shrink_Shorts", on ? 100 : 0) };

        // ---------------------------------------------------------------- 메뉴
        static VRCExpressionParameters Parameters()
        {
            var p = ScriptableObject.CreateInstance<VRCExpressionParameters>();
            VRCExpressionParameters.Parameter Q(string n, VRCExpressionParameters.ValueType t, float d, bool save) => new VRCExpressionParameters.Parameter { name = n, valueType = t, defaultValue = d, saved = save, networkSynced = true };
            p.parameters = new[] { Q("Hoodie", VRCExpressionParameters.ValueType.Bool, 1, true), Q("Shorts", VRCExpressionParameters.ValueType.Bool, 1, true), Q("Face", VRCExpressionParameters.ValueType.Int, 0, false), Q("GestureFace", VRCExpressionParameters.ValueType.Bool, 1, true) };
            return Keep(Home + "/Menu/HanSeohyun_Parameters.asset", p);
        }
        static Control Item(string name, string icon, Control.ControlType type, string param = null, float value = 1, VRCExpressionsMenu sub = null) => new Control { name = name, icon = Icon(icon), type = type, parameter = new Control.Parameter { name = param ?? "" }, value = value, subMenu = sub, subParameters = new Control.Parameter[0], labels = new Control.Label[0] };
        static Texture2D Icon(string n)
        {
            var path = Home + "/Menu/Icons/" + n + ".png"; var i = AssetImporter.GetAtPath(path) as TextureImporter; if (i == null) return null;
            if (i.maxTextureSize != 256 || i.mipmapEnabled) { i.textureType = TextureImporterType.Default; i.alphaIsTransparency = true; i.mipmapEnabled = false; i.maxTextureSize = 256; i.textureCompression = TextureImporterCompression.Compressed; i.SaveAndReimport(); }
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }
        static VRCExpressionsMenu Page(string name, IEnumerable<Control> items, VRCExpressionParameters p) { var m = ScriptableObject.CreateInstance<VRCExpressionsMenu>(); m.controls = items.ToList(); m.Parameters = p; return Keep(Home + "/Menu/" + name + ".asset", m); }
        static VRCExpressionsMenu Menu(VRCExpressionParameters p)
        {
            Control Of(Face f) => Item(f.name, "Face_" + f.name, Control.ControlType.Toggle, "Face", f.id);
            var two = Page("HanSeohyun_Face2", D.faces.Skip(7).Select(Of), p); var one = Page("HanSeohyun_Face1", D.faces.Take(7).Select(Of).Append(Item("More", "Face_More", Control.ControlType.SubMenu, sub: two)), p);
            return Page("HanSeohyun_Menu", new[] { Item("Hoodie", "Hoodie", Control.ControlType.Toggle, "Hoodie"), Item("Shorts", "Shorts", Control.ControlType.Toggle, "Shorts"), Item("Face", "Face_Smile", Control.ControlType.SubMenu, sub: one), Item("Gesture Face", "Gesture", Control.ControlType.Toggle, "GestureFace") }, p);
        }

        // ---------------------------------------------------------------- 프리팹
        static string Prefab(AnimatorController fx, VRCExpressionParameters prm, VRCExpressionsMenu menu)
        {
            foreach (var o in UnityEngine.Object.FindObjectsOfType<VRCAvatarDescriptor>()) if (PrefabUtility.GetCorrespondingObjectFromSource(o.gameObject) == AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath) && File.Exists(PrefabPath)) UnityEngine.Object.DestroyImmediate(o.gameObject);
            var go = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(Fbx)); go.name = "HanSeohyun"; go.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
            var B = go.GetComponentsInChildren<Transform>(true).GroupBy(t => t.name).ToDictionary(g => g.Key, g => g.First()); Transform T(string n) => B.TryGetValue(n, out var t) ? t : throw new Exception("뼈 " + n + " 이(가) 모델에 없어.");
            SkinnedMeshRenderer R(string n) => T(n).GetComponent<SkinnedMeshRenderer>(); int tris = 0;
            foreach (var r in go.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                r.rootBone = T("Hips"); r.localBounds = new Bounds(Vector3.zero, Vector3.one * 2.2f); r.probeAnchor = T("Chest"); r.updateWhenOffscreen = false; r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On; tris += r.sharedMesh.triangles.Length / 3;
                if (r.sharedMaterials.Any(m => m == null || !m.shader.name.Contains("lilToon"))) Fail(r.name + " 메시에 머티리얼이 연결되지 않았어.");
            }
            void Set(string mesh, string shape, float v) { var r = R(mesh); int k = r.sharedMesh.GetBlendShapeIndex(shape); if (k < 0) Fail(mesh + " 메시에 " + shape + " 셰이프키가 없어."); r.SetBlendShapeWeight(k, v); }
            Set("Body_base", "Shrink_Hoodie", 100); Set("Body_base", "Shrink_Shorts", 100); Set("Shorts", "Shrink_Hoodie", 100); Set("Hair", "HoodieOff", 0); T("Bra").gameObject.SetActive(false); T("Panty").gameObject.SetActive(false);

            // 보조 뼈: 어깨, 팔꿈치, 골반, 무릎이 접힐 때 꺼지지 않게 절반만 따라가고, 손목을 돌리면 팔뚝도 같이 돌아감
            foreach (var q in D.constraints)
            {
                var t = T(q.bone); var c = t.gameObject.AddComponent<VRCRotationConstraint>(); c.Sources.Add(new VRCConstraintSource { SourceTransform = T(q.source), Weight = 1 });
                c.GlobalWeight = q.weight; c.RotationAtRest = t.localEulerAngles; c.RotationOffset = Vector3.zero; c.AffectsRotationX = !q.twist; c.AffectsRotationY = true; c.AffectsRotationZ = !q.twist; c.IsActive = true; c.Locked = true; c.ApplyConfigurationChanges();
            }

            // 흔들리는 것들
            var cols = new Dictionary<string, VRCPhysBoneColliderBase>();
            foreach (var q in D.colliders)
            {
                var o = new GameObject("Collider_" + q.name); o.transform.SetParent(T(q.bone), false); var c = o.AddComponent<VRCPhysBoneCollider>(); c.position = V(q.pos); c.radius = q.radius; c.height = q.height;
                c.shapeType = q.height > 0 ? VRCPhysBoneColliderBase.ShapeType.Capsule : VRCPhysBoneColliderBase.ShapeType.Sphere; c.rotation = q.height > 0 ? Quaternion.FromToRotation(Vector3.up, V(q.dir)) : Quaternion.identity; cols[q.name] = c;
            }
            int moved = 0, checks = 0;
            foreach (var q in D.physbones)
            {
                var t = T(q.root); var p = t.gameObject.AddComponent<VRCPhysBone>(); p.version = VRCPhysBoneBase.Version.Version_1_1; p.rootTransform = t; p.multiChildType = VRCPhysBoneBase.MultiChildType.Ignore; p.integrationType = VRCPhysBoneBase.IntegrationType.Simplified;
                p.pull = q.pull; p.spring = q.spring; p.gravity = q.gravity; p.gravityFalloff = q.falloff; p.immobileType = VRCPhysBoneBase.ImmobileType.World; p.immobile = q.immobile; p.limitType = VRCPhysBoneBase.LimitType.Angle; p.maxAngleX = q.angle; p.radius = q.radius; p.maxSquish = q.squish;
                p.allowCollision = p.allowGrabbing = p.allowPosing = q.touch ? VRCPhysBoneBase.AdvancedBool.True : VRCPhysBoneBase.AdvancedBool.False; p.colliders = q.colliders.Select(n => cols[n]).ToList();
                int n0 = t.GetComponentsInChildren<Transform>(true).Length; moved += n0; checks += n0 * q.colliders.Length;
            }

            // 아바타 정보
            var a = go.GetComponent<Animator>(); if (a == null) a = go.AddComponent<Animator>(); a.runtimeAnimatorController = null; a.applyRootMotion = true;
            var d = go.AddComponent<VRCAvatarDescriptor>(); var face = R("Body"); d.ViewPosition = V(D.view); d.lipSync = VRC.SDKBase.VRC_AvatarDescriptor.LipSyncStyle.VisemeBlendShape; d.VisemeSkinnedMesh = face; d.VisemeBlendShapes = D.visemes;
            foreach (var s in D.visemes) if (face.sharedMesh.GetBlendShapeIndex(s) < 0) Fail("얼굴에 " + s + " 셰이프키가 없어.");
            VRCAvatarDescriptor.CustomEyeLookSettings.EyeRotations E(float x, float y) => new VRCAvatarDescriptor.CustomEyeLookSettings.EyeRotations { linked = true, left = T("Eye_L").localRotation * Quaternion.Euler(x, y, 0), right = T("Eye_R").localRotation * Quaternion.Euler(x, y, 0) };
            d.enableEyeLook = true; var e = d.customEyeLookSettings; e.eyeMovement = new VRCAvatarDescriptor.CustomEyeLookSettings.EyeMovements { confidence = .5f, excitement = .5f }; e.leftEye = T("Eye_L"); e.rightEye = T("Eye_R");
            e.eyesLookingStraight = E(0, 0); e.eyesLookingUp = E(-D.lookUp, 0); e.eyesLookingDown = E(D.lookDown, 0); e.eyesLookingLeft = E(0, -D.lookSide); e.eyesLookingRight = E(0, D.lookSide);
            e.eyelidType = VRCAvatarDescriptor.EyelidType.Blendshapes; e.eyelidsSkinnedMesh = face; e.eyelidsBlendshapes = new[] { face.sharedMesh.GetBlendShapeIndex("Eye_Blink"), -1, -1 }; d.customEyeLookSettings = e;
            VRCAvatarDescriptor.CustomAnimLayer L(VRCAvatarDescriptor.AnimLayerType t, RuntimeAnimatorController c = null) => new VRCAvatarDescriptor.CustomAnimLayer { type = t, isDefault = c == null, isEnabled = c != null, animatorController = c };
            d.customizeAnimationLayers = true; d.baseAnimationLayers = new[] { L(VRCAvatarDescriptor.AnimLayerType.Base), L(VRCAvatarDescriptor.AnimLayerType.Additive), L(VRCAvatarDescriptor.AnimLayerType.Gesture), L(VRCAvatarDescriptor.AnimLayerType.Action), L(VRCAvatarDescriptor.AnimLayerType.FX, fx) };
            d.specialAnimationLayers = new[] { L(VRCAvatarDescriptor.AnimLayerType.Sitting), L(VRCAvatarDescriptor.AnimLayerType.TPose), L(VRCAvatarDescriptor.AnimLayerType.IKPose) }; d.customExpressions = true; d.expressionsMenu = menu; d.expressionParameters = prm;

            PrefabUtility.SaveAsPrefabAssetAndConnect(go, PrefabPath, InteractionMode.AutomatedAction, out bool ok); if (!ok) Fail("프리팹을 저장하지 못했어."); Selection.activeGameObject = go;
            return $"폴리곤 {tris:N0} / 흔들리는 뼈 {moved} / 충돌 검사 {checks} / 메뉴 용량 {prm.CalcTotalCost()}비트";
        }
#endif

        // ---------------------------------------------------------------- 배포용 패키지
        [MenuItem("HanSeohyun/2. 배포용 패키지 내보내기")]
        static void Export()
        {
            if (!File.Exists(PrefabPath)) { EditorUtility.DisplayDialog(Title, "먼저 '1. 아바타 만들기'를 눌러 줘.", "확인"); return; }
            var data = JsonUtility.FromJson<Data>(File.ReadAllText(Home + "/Editor/setup.json")); var file = EditorUtility.SaveFilePanel("배포용 패키지", "", "HanSeohyun_v" + data.version, "unitypackage"); if (string.IsNullOrEmpty(file)) return;
            ExportTo(file); EditorUtility.RevealInFinder(file);
        }
        // -executeMethod HanSeohyun.HanSeohyunSetup.ExportBatch -hanOut <만들 .unitypackage 경로>
        public static void ExportBatch()
        {
            var a = Environment.GetCommandLineArgs(); int k = Array.IndexOf(a, "-hanOut"); if (k < 0 || k + 1 >= a.Length) Fail("-hanOut <file> is missing."); if (!File.Exists(PrefabPath)) Fail("Run BuildBatch first: " + PrefabPath + " does not exist.");
            ExportTo(a[k + 1]); Debug.Log("[HanSeohyun] EXPORT OK  " + a[k + 1]);
        }
        static void ExportTo(string file)
        {
            AssetDatabase.SaveAssets(); var list = AssetDatabase.FindAssets("", new[] { Home }).Select(AssetDatabase.GUIDToAssetPath).Distinct().Where(p => !p.StartsWith(Home + "/Editor") && !AssetDatabase.IsValidFolder(p)).ToArray();
            AssetDatabase.ExportPackage(list, file, ExportPackageOptions.Default); Debug.Log("[한서현] 배포용 패키지: " + list.Length + "개 파일 -> " + file);
        }
    }
}
