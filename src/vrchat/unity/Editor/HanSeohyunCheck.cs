// 만들어진 아바타를 검사하고 사진을 찍는 에디터 스크립트. 다른 파일에 기대지 않으므로, 배포용 패키지를 새 프로젝트에 넣고 시험할 때는 이 파일만 복사하면 됨.
//   메뉴 HanSeohyun > 3. 검사하기
//   명령어: Unity -batchmode -quit -projectPath ... -executeMethod HanSeohyun.HanSeohyunCheck.CheckBatch -hanOut <폴더>
//   결과: <폴더>/report.txt (한 줄에 하나씩 OK / FAIL) 와 사진 8장. FAIL 이 있으면 종료 코드가 0이 아님. 사진이 필요하므로 -nographics 는 쓰지 말 것.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
#if VRC_SDK_VRCSDK3
using VRC.SDK3.Avatars.Components;
using VRC.SDK3.Dynamics.Constraint.Components;
using VRC.SDK3.Dynamics.PhysBone.Components;
#endif

namespace HanSeohyun
{
    public static class HanSeohyunCheck
    {
        const string PrefabPath = "Assets/HanSeohyun/HanSeohyun.prefab"; const int Triangles = 62307;
        static readonly string[] Meshes = { "Body", "Body_base", "Bra", "Hair", "Hoodie", "Panty", "Shorts" };
        static List<string> Lines; static int Bad;
        static void Is(bool ok, string what) { Lines.Add((ok ? "OK    " : "FAIL  ") + what); if (!ok) Bad++; }

        [MenuItem("HanSeohyun/3. 검사하기")]
        static void Menu() { var dir = Path.GetFullPath("HanSeohyun_Check"); Run(dir); EditorUtility.RevealInFinder(dir + "/report.txt"); }
        public static void CheckBatch()
        {
            var a = Environment.GetCommandLineArgs(); int k = Array.IndexOf(a, "-hanOut"); if (k < 0 || k + 1 >= a.Length) throw new Exception("-hanOut <folder> is missing.");
            Run(a[k + 1]); if (Bad > 0) throw new Exception("[HanSeohyun] CHECK FAILED  " + Bad + " problem(s), see report.txt"); Debug.Log("[HanSeohyun] CHECK OK");
        }

        static void Run(string dir)
        {
            Directory.CreateDirectory(dir); Lines = new List<string> { "Unity " + Application.unityVersion + " / color space " + PlayerSettings.colorSpace }; Bad = 0;
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath); Is(prefab != null, "prefab exists: " + PrefabPath);
            if (prefab != null)
            {
                var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab); go.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
                try { Step("structure", () => Structure(go)); Step("avatar", () => Avatar(go)); Step("pictures", () => Pictures(go, dir)); } finally { UnityEngine.Object.DestroyImmediate(go); }
            }
            Lines.Add(Bad == 0 ? "RESULT OK" : "RESULT FAIL " + Bad); File.WriteAllLines(dir + "/report.txt", Lines); Debug.Log("[HanSeohyun]\n" + string.Join("\n", Lines));
        }
        static void Step(string name, Action a) { try { a(); } catch (Exception e) { Is(false, name + " stopped: " + e); } }

        static void Structure(GameObject go)
        {
            int lost = go.GetComponentsInChildren<Transform>(true).Sum(t => GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(t.gameObject)); Is(lost == 0, "missing scripts: " + lost);
            var all = go.GetComponentsInChildren<SkinnedMeshRenderer>(true); var names = all.Select(r => r.name).OrderBy(n => n, StringComparer.Ordinal).ToArray(); Is(names.SequenceEqual(Meshes), "meshes: " + string.Join(", ", names));
            int tris = all.Where(r => r.sharedMesh != null).Sum(r => r.sharedMesh.triangles.Length / 3); Is(tris == Triangles, "triangles: " + tris + " (expected " + Triangles + ")");
            foreach (var r in all) foreach (var m in r.sharedMaterials)
                Is(m != null && m.shader != null && m.shader.name.Contains("lilToon") && m.shader.isSupported && m.GetTexture("_MainTex") != null, "material " + r.name + " / " + (m == null ? "none" : m.name + " / " + m.shader.name));
            foreach (var x in new[] { "Hoodie", "Shorts" }) Is(all.Any(r => r.name == x && r.gameObject.activeSelf), x + " is on at the start");
            foreach (var x in new[] { "Bra", "Panty" }) Is(all.Any(r => r.name == x && !r.gameObject.activeSelf), x + " is off at the start");
            var an = go.GetComponent<Animator>(); Is(an != null && an.avatar != null && an.avatar.isValid && an.avatar.isHuman, "humanoid avatar");
            if (an != null && an.isHuman)
            {
                float head = an.GetBoneTransform(HumanBodyBones.Head).position.y, foot = an.GetBoneTransform(HumanBodyBones.LeftFoot).position.y; Is(head > 1.25f && head < 1.45f && foot > .02f && foot < .15f, $"size: head bone at {head:F3} m, foot bone at {foot:F3} m");
                Is(an.GetBoneTransform(HumanBodyBones.LeftToes).position.z > an.GetBoneTransform(HumanBodyBones.LeftFoot).position.z, "faces +Z"); Is(an.GetBoneTransform(HumanBodyBones.LeftHand).position.x < 0, "left hand is on the avatar's left (-X)");
            }
        }

        static void Avatar(GameObject go)
        {
#if VRC_SDK_VRCSDK3
            var d = go.GetComponent<VRCAvatarDescriptor>(); Is(d != null, "avatar descriptor"); if (d == null) return;
            var mesh = d.VisemeSkinnedMesh != null ? d.VisemeSkinnedMesh.sharedMesh : null; int found = mesh == null || d.VisemeBlendShapes == null ? 0 : d.VisemeBlendShapes.Count(n => mesh.GetBlendShapeIndex(n) >= 0); Is(found == 15, "visemes: " + found + " of 15");
            Is(Mathf.Abs(d.ViewPosition.y - 1.443f) < .02f && d.ViewPosition.z > .05f, "view position: " + d.ViewPosition.ToString("F3")); var e = d.customEyeLookSettings; Is(d.enableEyeLook && e.leftEye != null && e.rightEye != null, "eye look"); Is(e.eyelidsBlendshapes != null && e.eyelidsBlendshapes.Length == 3 && e.eyelidsBlendshapes[0] >= 0, "blinking");
            int pb = go.GetComponentsInChildren<VRCPhysBone>(true).Length, pc = go.GetComponentsInChildren<VRCPhysBoneCollider>(true).Length, rc = go.GetComponentsInChildren<VRCRotationConstraint>(true).Length; Is(pb == 8, "PhysBones: " + pb + " of 8"); Is(pc == 5, "colliders: " + pc + " of 5"); Is(rc == 10, "constraints: " + rc + " of 10");
            Is(d.expressionsMenu != null && d.expressionsMenu.controls.Count == 4 && d.expressionsMenu.controls.All(c => c.icon != null), "menu with 4 entries and icons"); Is(d.expressionParameters != null, "parameters: " + (d.expressionParameters == null ? 0 : d.expressionParameters.CalcTotalCost()) + " bits");
            var fx = d.baseAnimationLayers.FirstOrDefault(l => l.type == VRCAvatarDescriptor.AnimLayerType.FX).animatorController; Is(fx != null, "FX controller"); if (fx == null) return;
            // 클립이 가리키는 물체와 셰이프키가 전부 있는지
            int keys = 0; var lost = new List<string>(); var clips = fx.animationClips.Distinct().ToArray();
            foreach (var c in clips) foreach (var b in AnimationUtility.GetCurveBindings(c))
            {
                keys++; var t = go.transform.Find(b.path); var ok = t != null;
                if (ok && b.propertyName.StartsWith("blendShape.")) { var r = t.GetComponent<SkinnedMeshRenderer>(); ok = r != null && r.sharedMesh.GetBlendShapeIndex(b.propertyName.Substring(11)) >= 0; }
                if (!ok) lost.Add(c.name + ": " + b.path + " " + b.propertyName);
            }
            Is(clips.Length > 0 && lost.Count == 0, "animation: " + clips.Length + " clips, " + keys + " keys" + (lost.Count > 0 ? ", not found: " + string.Join("; ", lost.Take(8)) : ""));
            // 옷을 끄면 속옷이 반드시 켜져야 함
            float On(string clip, string mesh_) { var c = clips.FirstOrDefault(x => x.name == clip); if (c == null) return -1; var b = AnimationUtility.GetCurveBindings(c).FirstOrDefault(x => x.path == mesh_ && x.propertyName == "m_IsActive"); var q = b.path == null ? null : AnimationUtility.GetEditorCurve(c, b); return q == null ? -1 : q.Evaluate(0); }
            Is(On("Hoodie_Off", "Hoodie") == 0 && On("Hoodie_Off", "Bra") == 1, "Hoodie off turns the bra on"); Is(On("Shorts_Off", "Shorts") == 0 && On("Shorts_Off", "Panty") == 1, "Shorts off turns the panties on");
#else
            Is(false, "VRChat SDK (Avatars) is not in this project");
#endif
        }

        // reference 폴더의 사진과 같은 카메라. 항상 옷을 입은 상태로만 찍음
        static void Pictures(GameObject go, string dir)
        {
            ShaderUtil.allowAsyncCompilation = false; const int layer = 31; foreach (var t in go.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = layer;
            var o = new GameObject("CheckCamera"); var cam = o.AddComponent<Camera>(); cam.enabled = false; cam.cullingMask = 1 << layer; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.812f, .878f, .871f); cam.fieldOfView = 20; cam.nearClipPlane = .05f; cam.farClipPlane = 30;
            var lo = new GameObject("CheckLight"); var light = lo.AddComponent<Light>(); light.type = LightType.Directional; light.intensity = 1; light.color = Color.white; light.cullingMask = 1 << layer; var others = UnityEngine.Object.FindObjectsOfType<Light>().Where(x => x != light && x.enabled).ToArray(); foreach (var x in others) x.enabled = false;
            var mode = RenderSettings.ambientMode; var amb = RenderSettings.ambientLight; RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight = new Color(.35f, .35f, .35f);
            var face = go.GetComponentsInChildren<SkinnedMeshRenderer>(true).First(r => r.name == "Body");
            try
            {
                void Shot(string name, float az, float y, float dist, int w, int h, string shape = null)
                {
                    int k = shape == null ? -1 : face.sharedMesh.GetBlendShapeIndex(shape); if (shape != null) { Is(k >= 0, "shape key " + shape); if (k >= 0) face.SetBlendShapeWeight(k, 100); }
                    var at = new Vector3(0, y, 0); float a = az * Mathf.Deg2Rad; o.transform.position = at + new Vector3(-Mathf.Sin(a), 0, Mathf.Cos(a)) * dist; o.transform.LookAt(at); lo.transform.position = Vector3.zero; lo.transform.rotation = Quaternion.LookRotation(-(o.transform.position + new Vector3(-1.2f, 2.2f, .6f) - at));
                    var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 4 }; cam.targetTexture = rt; cam.aspect = (float)w / h; cam.Render(); var old = RenderTexture.active; RenderTexture.active = rt; var p = new Texture2D(w, h, TextureFormat.RGB24, false); p.ReadPixels(new Rect(0, 0, w, h), 0, 0); p.Apply(); RenderTexture.active = old; cam.targetTexture = null;
                    File.WriteAllBytes(dir + "/" + name + ".png", p.EncodeToPNG());
                    // 분홍색(셰이더 오류)과 텅 빈 사진 잡기
                    var px = p.GetPixels32(); int pink = px.Count(c => c.r > 240 && c.g < 30 && c.b > 240), body = px.Count(c => Mathf.Abs(c.r - px[0].r) + Mathf.Abs(c.g - px[0].g) + Mathf.Abs(c.b - px[0].b) > 24); Is(pink < 50 && body > px.Length / 20, $"picture {name}: {100f * body / px.Length:F0}% covered, {pink} pink pixels");
                    UnityEngine.Object.DestroyImmediate(p); rt.Release(); UnityEngine.Object.DestroyImmediate(rt); if (k >= 0) face.SetBlendShapeWeight(k, 0);
                }
                Shot("1_front", 0, .8f, 5.4f, 1000, 1000); Shot("2_quarter", 35, .8f, 5.4f, 1000, 1000); Shot("3_side", 90, .8f, 5.4f, 1000, 1000); Shot("4_back", 180, .8f, 5.4f, 1000, 1000);
                Shot("5_face", 10, 1.42f, 1.5f, 800, 800); Shot("6_smile", 10, 1.42f, 1.5f, 800, 800, "Expr_Smile"); Shot("7_happy", 10, 1.42f, 1.5f, 800, 800, "Expr_Happy"); Shot("8_mouth_aa", 10, 1.42f, 1.5f, 800, 800, "vrc.v_aa");
            }
            finally { RenderSettings.ambientMode = mode; RenderSettings.ambientLight = amb; foreach (var x in others) x.enabled = true; UnityEngine.Object.DestroyImmediate(o); UnityEngine.Object.DestroyImmediate(lo); }
        }
    }
}
