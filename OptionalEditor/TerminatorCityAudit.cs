#if UNITY_EDITOR
// Optional editor utility. Copy just this file into Assets/Editor/ in a test project.
// No runtime component, automatic callback, SDK reference, scene edit, build or upload.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace TerminatorCity.Tools
{
    internal static class TerminatorCityAudit
    {
        const string Title = "Terminator City / Import audit 1.0";
        const string Descriptor = "VRC.SDK3.Components.VRCSceneDescriptor";
        const string Pipeline = "VRC.Core.PipelineManager";
        static readonly CultureInfo Inv = CultureInfo.InvariantCulture;

        sealed class Report
        {
            readonly StringBuilder body = new StringBuilder();
            int failures, warnings, skipped, checks;
            public void Note(string message) { body.AppendLine("       " + message); }
            public void Fail(string message) { failures++; body.AppendLine("[FAIL] " + message); }
            public void Warn(string message) { warnings++; body.AppendLine("[WARN] " + message); }
            public void Skip(string message) { skipped++; body.AppendLine("[SKIP] " + message); }
            public void Part(string label, Action check)
            {
                int before = failures + warnings + skipped;
                body.AppendLine("\n◆ " + label);
                try { check(); }
                catch (Exception e) { Skip(label + " の検査を中断しました (" + e.GetType().Name + ")"); }
                if (before == failures + warnings + skipped)
                {
                    checks++;
                    body.AppendLine("[PASS] " + label);
                }
            }
            public void Write()
            {
                string status = failures != 0 ? "FAIL" : skipped + warnings != 0 || checks == 0 ? "REVIEW" : "PASS";
                string text = Title + "   " + status + "\n" +
                    $"合格項目 {checks} / 不合格 {failures} 件 / 要確認 {warnings} 件 / 未確認 {skipped} 件\n" +
                    "開いているシーンの静的検査です。SDKビルド、実機歩行、全描画条件は対象外です。\n" + body;
                string filename = "TerminatorCity-Audit-" + DateTime.UtcNow.ToString("yyyyMMdd-HHmmss-fffffff", Inv) + "Z.txt";
                string output;
                try
                {
                    string temp = Path.Combine(Project, "Temp");
                    Directory.CreateDirectory(temp);
                    using (var file = new FileStream(Path.Combine(temp, filename), FileMode.CreateNew, FileAccess.Write))
                    using (var writer = new StreamWriter(file, new UTF8Encoding(true))) writer.Write(text);
                    output = "保存先  Temp/" + filename;
                }
                catch (Exception e) { output = "保存できませんでした。Console の記録を使用してください (" + e.GetType().Name + ")"; }
                Debug.Log(text + "\n" + output);
            }
        }

        static string Project { get { return Path.GetDirectoryName(Application.dataPath); } }

        [MenuItem("Tools/Terminator City/Audit Active Scene")]
        static void Run()
        {
            var r = new Report();
            try
            {
                r.Note(DateTime.UtcNow.ToString("u", Inv) + "  Unity " + Application.unityVersion);
                if (EditorApplication.isCompiling || EditorApplication.isUpdating || EditorApplication.isPlayingOrWillChangePlaymode)
                {
                    r.Skip("Play を停止し、インポートとコンパイルの完了後に再実行してください。");
                    return;
                }
                Scene scene = SceneManager.GetActiveScene();
                if (!scene.IsValid() || !scene.isLoaded || SceneManager.sceneCount != 1 ||
                    scene.name != "TerminatorCity" || !scene.path.StartsWith("Assets/", StringComparison.Ordinal))
                {
                    r.Skip("TerminatorCity.unity だけを開いて実行してください。");
                    return;
                }
                r.Note(scene.path);
                GameObject[] roots = scene.GetRootGameObjects();
                GameObject[] towns = roots.Where(o => o.name == "Terminator City").ToArray();
                if (towns.Length != 1) { r.Fail("ルートの Terminator City が一意に見つかりません。"); return; }
                GameObject town = towns[0];
                bool dirty = scene.isDirty;
                string folder = Path.GetDirectoryName(Path.Combine(Project, scene.path));
                r.Part("シーンと描画設定", () =>
                {
                    if (dirty) r.Warn("編集中の変更があります。ハッシュは保存済みファイルだけに対応します。");
                    using (var stream = File.OpenRead(Path.Combine(Project, scene.path)))
                    using (var sha = SHA256.Create())
                        r.Note("scene SHA-256  " + BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "").ToLowerInvariant());
                    if (!town.activeInHierarchy) r.Fail("Terminator City が無効です。");
                    r.Note(EditorUserBuildSettings.activeBuildTarget + "  " + SystemInfo.graphicsDeviceType + "  " + QualitySettings.activeColorSpace);
                    if (Application.unityVersion != "2022.3.22f1") r.Warn("想定した Unity 2022.3.22f1 と異なります。");
                    if (EditorUserBuildSettings.activeBuildTarget != BuildTarget.StandaloneWindows64) r.Warn("対象は Windows 64-bit です。");
                    if (GraphicsSettings.currentRenderPipeline != null) r.Fail("Built-in Render Pipeline 以外が有効です。");
                    if (RenderSettings.fog) r.Warn("Fog が有効です。月面の遠景を確認してください。");
                });
                Transform arrival = roots.Where(o => o.name == "Arrival - Observatory").Select(o => o.transform).FirstOrDefault();
                Transform spawn = null;
                r.Part("Worlds SDK とスポーン", () => spawn = Sdk(roots, r));
                var mats = new HashSet<Material>();
                r.Part("メッシュと描画参照", () => Meshes(town, folder, mats, r));
                r.Part("シェーダーとテクスチャ", () => Shaders(mats, folder, r));
                r.Part("アニメーション", () => Animations(town, folder, r));
                r.Part("歩行経路と境界", () =>
                {
                    if (spawn == null) r.Warn("SDK の開始地点を取得できず Arrival - Observatory を代用します。");
                    Transform start = spawn != null ? spawn : arrival;
                    if (start == null) { r.Skip("開始地点がありません。"); return; }
                    Walk(town, start.position, r);
                });
                if (dirty != scene.isDirty) r.Warn("検査中にシーンの変更状態が変わりました。内容を確認してください。");
            }
            catch (Exception e) { r.Skip("検査を完了できませんでした (" + e.GetType().Name + ")"); }
            finally { r.Write(); }
        }

        static Type SdkType(string name)
        {
            return AppDomain.CurrentDomain.GetAssemblies().Select(a => a.GetType(name, false))
                .FirstOrDefault(t => t != null && typeof(Component).IsAssignableFrom(t));
        }

        static Transform Sdk(GameObject[] roots, Report r)
        {
            Type desc = SdkType(Descriptor), manager = SdkType(Pipeline);
            var objects = roots.SelectMany(o => o.GetComponentsInChildren<Transform>(true)).Select(t => t.gameObject);
            var components = new List<Component>();
            int missing = 0, sdkMissing = 0;
            foreach (GameObject go in objects)
            foreach (Component c in go.GetComponents<Component>())
            {
                if (c != null) components.Add(c);
                else if (go.name == "VRCWorld" && (desc == null || manager == null)) sdkMissing++;
                else missing++;
            }
            if (missing != 0) r.Fail("Missing Script  " + missing + " 件");
            if (desc == null || manager == null)
            {
                r.Skip("Worlds SDK の型が読み込まれていません。VRCWorld の未解決スクリプト " + sdkMissing + " 件");
                return null;
            }
            var ds = components.Where(c => desc.IsInstanceOfType(c)).ToArray();
            var ps = components.Where(c => manager.IsInstanceOfType(c)).ToArray();
            r.Note($"VRCSceneDescriptor {ds.Length} / PipelineManager {ps.Length}");
            if (ds.Length != 1 || ps.Length != 1) { r.Fail("各コンポーネントが 1 個ずつ必要です。"); return null; }
            if (ds[0].gameObject != ps[0].gameObject || !ds[0].gameObject.activeInHierarchy)
                r.Fail("SDK コンポーネントの配置または有効状態が配布版と異なります。");
            foreach (Component c in new[] { ds[0], ps[0] })
                if (c is Behaviour b && !b.enabled) r.Warn(c.GetType().Name + " が無効です。");
            using (var p = new SerializedObject(ps[0]))
            {
                var id = p.FindProperty("blueprintId");
                if (id != null && id.propertyType == SerializedPropertyType.String && !string.IsNullOrEmpty(id.stringValue))
                    r.Warn("既存ワールドへの関連付けがあります。識別子は記録しません。");
            }
            using (var d = new SerializedObject(ds[0]))
            {
                var camera = d.FindProperty("ReferenceCamera");
                if (camera == null || camera.propertyType != SerializedPropertyType.ObjectReference) r.Skip("ReferenceCamera の形式を確認できません。");
                else
                {
                    var go = camera.objectReferenceValue as GameObject;
                    var cam = go != null ? go.GetComponent<Camera>() : camera.objectReferenceValue as Camera;
                    if (cam == null) r.Fail("参照カメラがありません。");
                    else
                    {
                        r.Note($"Camera  near {cam.nearClipPlane:F2} m / far {cam.farClipPlane:F0} m");
                        if (cam.farClipPlane <= 1700) r.Warn("地球が遠方クリップ面にかかる可能性があります。");
                    }
                }
                var list = d.FindProperty("spawns");
                if (list == null || !list.isArray) { r.Skip("SDK の spawns を読み取れません。"); return null; }
                if (list.arraySize == 0) { r.Fail("スポーンが空です。"); return null; }
                if (list.arraySize > 1) r.Warn("複数の開始地点があります。経路は先頭だけを検査します。");
                Transform start = list.GetArrayElementAtIndex(0).objectReferenceValue as Transform;
                if (start == null || !start.gameObject.activeInHierarchy) { r.Fail("先頭スポーンが無効です。"); return null; }
                var bottom = d.FindProperty("RespawnHeightY");
                if (bottom == null || bottom.propertyType != SerializedPropertyType.Float) r.Skip("RespawnHeightY が未確認です。");
                else if (bottom.floatValue >= start.position.y) r.Fail("復帰高度が開始位置以上です。");
                r.Note("開始地点  " + start.position.ToString("F2"));
                return start;
            }
        }

        static bool Finite(float f) { return !float.IsNaN(f) && !float.IsInfinity(f); }
        static bool Finite(Vector3 v) { return Finite(v.x) && Finite(v.y) && Finite(v.z); }

        // Compare imported objects to the adjacent distribution files. A customized copy can differ.
        static void CheckFiles<T>(Report r, string folder, string sub, string pattern, IEnumerable<T> assets)
            where T : UnityEngine.Object
        {
            string dir = Path.Combine(folder, sub);
            if (!Directory.Exists(dir)) { r.Warn(sub + " フォルダーの照合を省略しました。"); return; }
            var paths = new HashSet<string>(assets.Select(a => Path.GetFullPath(Path.Combine(Project, AssetDatabase.GetAssetPath(a)))),
                StringComparer.OrdinalIgnoreCase);
            var files = Directory.GetFiles(dir, pattern);
            string[] unused = files.Where(f => !paths.Contains(Path.GetFullPath(f))).ToArray();
            if (unused.Length != 0 || paths.Count != files.Length)
                r.Warn($"{sub}/{pattern} 配布フォルダー {files.Length} / 参照 {paths.Count} / 未参照 {unused.Length}  " +
                    string.Join(", ", unused.Take(3).Select(f => Path.GetFileName(f))));
        }

        static void Meshes(GameObject town, string folder, HashSet<Material> mats, Report r)
        {
            var unique = new HashSet<Mesh>();
            var filters = town.GetComponentsInChildren<MeshFilter>(true);
            var renderers = town.GetComponentsInChildren<MeshRenderer>(true);
            if (filters.Length == 0 || filters.Length != renderers.Length) r.Fail("MeshFilter と MeshRenderer の組数を確認してください。");
            long vertices = 0, triangles = 0;
            bool palette = renderers.Any(o => o.sharedMaterials.Any(m =>
                m != null && m.shader != null && m.HasProperty("_Palette")));
            foreach (var f in filters)
            {
                Mesh m = f.sharedMesh;
                if (m == null) { r.Fail(f.name + " の Mesh 参照が空です。"); continue; }
                var renderer = f.GetComponent<MeshRenderer>();
                if (renderer == null) r.Fail(m.name + " に MeshRenderer がありません。");
                else
                {
                    if (!renderer.enabled || !f.gameObject.activeInHierarchy) r.Warn(m.name + " が無効です。");
                    var assigned = renderer.sharedMaterials;
                    if (assigned.Length < m.subMeshCount || assigned.Any(mat => mat == null)) r.Fail(m.name + " のマテリアル参照が不足しています。");
                    foreach (var mat in assigned) if (mat != null) mats.Add(mat);
                }
                if (!unique.Add(m)) continue;
                if (m.vertexCount < 3 || m.subMeshCount < 1 || !Finite(m.bounds.center) ||
                    !Finite(m.bounds.extents) || m.bounds.extents.sqrMagnitude <= 0) r.Fail(m.name + " の頂点数または Bounds が不正です。");
                if (!Attribute(m, VertexAttribute.Position, 3) || !Attribute(m, VertexAttribute.Normal, 3) ||
                    !Attribute(m, VertexAttribute.Color, 4) || !Attribute(m, VertexAttribute.TexCoord0, palette ? 3 : 2))
                    r.Fail(m.name + " の位置・法線・色・UV0 のいずれかが不足しています。");
                vertices += m.vertexCount;
                for (int i = 0; i < m.subMeshCount; i++)
                {
                    uint count = m.GetIndexCount(i);
                    if (m.GetTopology(i) != MeshTopology.Triangles || count == 0 || count % 3 != 0)
                        r.Fail(m.name + " の三角形インデックス数またはトポロジーが不正です。");
                    else triangles += count / 3;
                }
            }
            r.Note($"MeshFilter {filters.Length} / Mesh {unique.Count} / 頂点 {vertices} / 三角形 {triangles} / Material {mats.Count}");
            CheckFiles(r, folder, "Meshes", "*.asset", unique);
            CheckFiles(r, folder, "Materials", "*.mat", mats);
        }

        static bool Attribute(Mesh m, VertexAttribute attr, int dimension)
        {
            return m.HasVertexAttribute(attr) && m.GetVertexAttributeDimension(attr) >= dimension;
        }

        static void Shaders(HashSet<Material> mats, string folder, Report r)
        {
            if (mats.Count == 0) { r.Skip("検査できるマテリアルがありません。"); return; }
            var shaders = new HashSet<Shader>();
            var maps = new HashSet<Texture>();
            var atlases = new Dictionary<Texture, string>();
            string[] fields = { "_SunAtlas", "_Palette", "_Reflections" };
            foreach (var mat in mats)
            {
                var s = mat.shader;
                if (s == null || s.name != "TerminatorCity/LunarSurface")
                {
                    r.Fail(mat.name + " で LunarSurface を取得できません。");
                    continue;
                }
                shaders.Add(s);
                foreach (string key in fields)
                {
                    if (key != "_SunAtlas" && !mat.HasProperty(key)) continue;
                    var t = mat.HasProperty(key) ? mat.GetTexture(key) : null;
                    if (t == null) { r.Fail(mat.name + " の " + key + " が空です。"); continue; }
                    string role;
                    if (atlases.TryGetValue(t, out role) && role != key) r.Fail(role + " と " + key + " が同じ画像です。");
                    atlases[t] = key;
                }
                if (mat.HasProperty("_Palette") && mat.name != "flat" && mat.name != "glass")
                {
                    var surface = mat.HasProperty("_MainTex") ? mat.GetTexture("_MainTex") : null;
                    if (surface == null || surface.name != mat.name) r.Warn(mat.name + " と同名の _MainTex を確認できません。");
                }
                foreach (var prop in mat.GetTexturePropertyNames())
                {
                    var map = mat.GetTexture(prop);
                    if (map != null) maps.Add(map);  // Plain tints deliberately have no _MainTex.
                }
            }
            foreach (var s in shaders)
            {
                var messages = ShaderUtil.GetShaderMessages(s);
                r.Note(s.name + "  ShaderUtil メッセージ " + messages.Length + " 件");
                foreach (var msg in messages)
                {
                    string label = $"{msg.platform} L{msg.line}  {msg.message}";
                    if (msg.severity == UnityEditor.Rendering.ShaderCompilerMessageSeverity.Error) r.Fail(label);
                    else r.Warn(label);
                }
                if (SystemInfo.graphicsDeviceType == GraphicsDeviceType.Null) r.Skip("GPU がないため描画対応は未確認です。");
                else if (!s.isSupported) r.Fail(s.name + " は現在の描画環境でサポートされていません。");
            }
            if (ShaderUtil.anythingCompiling) r.Skip("シェーダーのコンパイル完了後に再実行してください。");
            foreach (var entry in atlases)
            {
                var t = entry.Key;
                string role = entry.Value;
                var importer = AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(t)) as TextureImporter;
                r.Note($"{role}  {t.name}  {t.width} × {t.height} px");
                if (importer == null) { r.Skip(role + " のインポート設定を取得できません。"); continue; }
                importer.GetSourceTextureWidthAndHeight(out int w, out int h);
                if (t.width != w || t.height != h) r.Warn(role + " の解像度が元画像と異なります。");
                var filter = role == "_Reflections" ? FilterMode.Bilinear : FilterMode.Point;
                if (importer.sRGBTexture || importer.mipmapEnabled || importer.filterMode != filter ||
                    importer.textureCompression != TextureImporterCompression.Uncompressed)
                    r.Warn(role + " は Linear、Mip Map なし、" + filter + "、非圧縮を想定しています。");
            }
            r.Note("参照テクスチャ  " + maps.Count);
            CheckFiles(r, folder, "Maps", "*.png", maps);
        }

        static void Animations(GameObject town, string folder, Report r)
        {
            var animators = town.GetComponentsInChildren<Animator>(true);
            var controllers = new HashSet<AnimatorController>();
            var clips = new HashSet<AnimationClip>();
            if (animators.Length == 0) r.Fail("Animator がありません。");
            int total = 0;
            foreach (Animator a in animators)
            {
                if (!a.enabled || !a.gameObject.activeInHierarchy) r.Fail(a.name + " が無効です。");
                if (a.runtimeAnimatorController == null) { r.Fail(a.name + " の Controller がありません。"); continue; }
                var controller = a.runtimeAnimatorController as AnimatorController;
                if (controller == null) { r.Skip(a.name + " の Controller は配布版と異なる形式です。"); continue; }
                controllers.Add(controller);
                var layers = controller.layers;
                var machine = layers.Length > 0 ? layers[0].stateMachine : null;
                var state = machine != null ? machine.defaultState : null;
                if (state == null || state.motion == null) { r.Fail(a.name + " の初期ステートまたは Motion が空です。"); continue; }
                var clip = state.motion as AnimationClip;
                if (clip == null) { r.Skip(a.name + " の初期 Motion が単独クリップではありません。"); continue; }
                clips.Add(clip);
                if (!Finite(clip.length) || clip.length <= 0 || !Finite(state.speed) || state.speed == 0 ||
                    !AnimationUtility.GetAnimationClipSettings(clip).loopTime) r.Fail(clip.name + " の長さ・速度・ループ設定を確認してください。");
                var bound = new HashSet<string>();
                var moving = new HashSet<string>();
                foreach (var b in AnimationUtility.GetCurveBindings(clip))
                {
                    if (b.type != typeof(Transform)) continue;
                    var curve = AnimationUtility.GetEditorCurve(clip, b);
                    if (curve == null || curve.length == 0) continue;
                    Transform target = string.IsNullOrEmpty(b.path) ? a.transform : a.transform.Find(b.path);
                    if (target == null)
                    {
                        if (bound.Add(b.path)) r.Fail(clip.name + " の参照先がありません  " + b.path);
                        continue;
                    }
                    bound.Add(b.path);
                    Keyframe[] keys = curve.keys;
                    if (keys.Any(k => !Finite(k.time) || !Finite(k.value))) { r.Fail(clip.name + " のキーに非有限値があります。"); continue; }
                    float v0 = curve.Evaluate(0), v1 = curve.Evaluate(clip.length);
                    if (!Finite(v0) || !Finite(v1)) { r.Fail(clip.name + " の端点が不正です。"); continue; }
                    bool euler = b.propertyName.IndexOf("Euler", StringComparison.OrdinalIgnoreCase) >= 0;
                    bool position = b.propertyName.StartsWith("m_LocalPosition.", StringComparison.Ordinal);
                    float gap = euler ? Mathf.DeltaAngle(v0, v1) : v1 - v0;
                    if ((euler || position) && Math.Abs(gap) > (euler ? .05f : .002f))
                        r.Warn(clip.name + " のループ境界を確認  " + b.path + "  " + b.propertyName);
                    if (keys.Any(k => Math.Abs(k.value - v0) > .0001f)) moving.Add(b.path);
                }
                if (moving.Count == 0) r.Fail(clip.name + " に変化する Transform 曲線が見つかりません。");
                else if (bound.Count != moving.Count) r.Warn(clip.name + " の一部の Transform に動きがありません。");
                r.Note($"{clip.name}  {clip.length:F2} s  可動パス {moving.Count}/{bound.Count}");
                total += moving.Count;
            }
            r.Note($"Animator {animators.Length} / クリップ {clips.Count} / 可動パス合計 {total}");
            CheckFiles(r, folder, "Motion", "*.controller", controllers);
            CheckFiles(r, folder, "Motion", "*.anim", clips);
        }

        // This numerical test uses the imported static BoxColliders only. It does not drive PhysX.
        struct Box
        {
            public Vector3 p, h, x, y, z;
            public bool floor;
        }

        static void Walk(GameObject town, Vector3 spawn, Report r)
        {
            if (!Finite(spawn)) { r.Fail("スポーン位置が不正です。"); return; }
            var boxes = new List<Box>();
            foreach (var c in town.GetComponentsInChildren<Collider>(true))
            {
                var b = c as BoxCollider;
                if (b == null || c.isTrigger || !c.enabled || !c.gameObject.activeInHierarchy)
                {
                    r.Warn(c.name + " の Collider は経路計算の対象外です。");
                    continue;
                }
                Transform t = b.transform;
                Vector3 scale = t.lossyScale;
                Box box = new Box {
                    p = t.TransformPoint(b.center), h = Vector3.Scale(b.size, scale) * .5f,
                    x = t.right, y = t.up, z = t.forward,
                    floor = b.name.IndexOf("floor", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        b.name.IndexOf("Habitat deck", StringComparison.OrdinalIgnoreCase) >= 0
                };
                if (!Finite(box.p) || !Finite(box.h) || !Finite(box.x) || !Finite(box.y) || !Finite(box.z) ||
                    box.h.x <= 0 || box.h.y <= 0 || box.h.z <= 0 || box.y.y < (box.floor ? .95f : .99999f))
                {
                    r.Skip(c.name + " の寸法または傾斜が経路検査の想定外です。");
                    return;
                }
                boxes.Add(box);
            }
            int floors = boxes.Count(b => b.floor);
            r.Note($"BoxCollider {boxes.Count} / 床 {floors} / 格子 0.05 m / 隣接高低差上限 0.011 m");
            if (floors == 0) { r.Fail("床を検出できません。"); return; }
            var grid = new WalkGrid();
            foreach (var b in boxes) if (b.floor) grid.Raster(b, 0, 0);
            int from = WalkGrid.Cell(spawn.x, spawn.z);
            if (from < 0 || !Finite(grid.level[from])) { r.Fail("開始地点の足下に床がありません。"); return; }
            float gap = spawn.y - grid.level[from];
            if (gap < -.01f || gap > .35f) r.Warn($"スポーンと床の高さの差 {gap:F3} m");
            grid.Test(boxes, from, .29f, 1.85f, r);
            grid.Test(boxes, from, .35f, 2.15f, r);
            grid.Test(boxes, from, .45f, 2.35f, r);
        }

        sealed class WalkGrid
        {
            const int X0 = -24, Z0 = -58, Width = 1320, Rows = 1800, N = Width * Rows;
            const int Density = 20;
            const float Step = 1f / Density;
            public readonly float[] level = new float[N];
            readonly byte[] visited = new byte[N]; // 0 open, 1 obstructed, 2 reachable
            readonly int[] queue = new int[N];
            static readonly float[,] Targets = {
                {0,2.69f}, {16,0}, {-16,0}, {0,-8}, {0,-16}, {-2.1f,-16}, {2.1f,-16},
                {0,-24}, {0,-32}, {12,-35}, {-12,-35}, {34.6f,0}, {34.6f,-32}, {34.6f,24},
                {-17.5f,-32}, {-17.5f,-45}, {-17.5f,-52}, {0,-52}, {8.8f,-52}
            };
            static readonly float[,] Barriers = {
                {0,4.8f}, {17.92f,3}, {0,-36.75f}, {-1.49f,-5}, {3,-9}, {6.21f,-16}, {12,-39}
            };

            public WalkGrid()
            {
                for (int i = 0; i < N; i++) level[i] = float.NaN;
            }

            public static int Cell(float x, float z)
            {
                int i = (int)Math.Round((x - X0) * Density);
                int j = (int)Math.Round((z - Z0) * Density);
                return i < 0 || j < 0 || i >= Width || j >= Rows ? -1 : j * Width + i;
            }

            public void Raster(Box b, float radius, float height)
            {
                float reach = b.h.x + b.h.y + b.h.z + radius + .01f;
                int i0 = Math.Max(0, (int)Math.Floor((b.p.x - X0 - reach) * Density));
                int i1 = Math.Min(Width - 1, (int)Math.Ceiling((b.p.x - X0 + reach) * Density));
                int j0 = Math.Max(0, (int)Math.Floor((b.p.z - Z0 - reach) * Density));
                int j1 = Math.Min(Rows - 1, (int)Math.Ceiling((b.p.z - Z0 + reach) * Density));
                for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    int k = j * Width + i;
                    if (!b.floor && (float.IsNaN(level[k]) || visited[k] != 0 ||
                        b.p.y + b.h.y <= level[k] + .035f || b.p.y - b.h.y >= level[k] + height)) continue;
                    float dx = (float)(i + X0 * Density) / Density - b.p.x;
                    float dz = (float)(j + Z0 * Density) / Density - b.p.z;
                    float a = b.x.x * dx + b.x.z * dz;
                    float c = b.z.x * dx + b.z.z * dz;
                    if (b.floor)
                    {
                        float dy = (b.h.y - b.y.x * dx - b.y.z * dz) / b.y.y;
                        if (Math.Abs(a + b.x.y * dy) <= b.h.x + .002f && Math.Abs(c + b.z.y * dy) <= b.h.z + .002f)
                            level[k] = b.p.y + dy;
                    }
                    else
                    {
                        a = Math.Max(0, Math.Abs(a) - b.h.x);
                        c = Math.Max(0, Math.Abs(c) - b.h.z);
                        if (a * a + c * c < radius * radius) visited[k] = 1;
                    }
                }
            }

            void TryVisit(int k, float current, ref int count)
            {
                if (visited[k] != 0 || float.IsNaN(level[k]) || Math.Abs(level[k] - current) > .011f) return;
                visited[k] = 2;
                queue[count++] = k;
            }

            public void Test(List<Box> boxes, int from, float radius, float height, Report r)
            {
                Array.Clear(visited, 0, N);
                foreach (var b in boxes) if (!b.floor) Raster(b, radius, height);
                int count = 0;
                TryVisit(from, level[from], ref count);
                for (int ptr = 0; ptr < count; ptr++)
                {
                    int k = queue[ptr];
                    if (k % Width != 0) TryVisit(k - 1, level[k], ref count);
                    if (k % Width != Width - 1) TryVisit(k + 1, level[k], ref count);
                    if (k >= Width) TryVisit(k - Width, level[k], ref count);
                    if (k < N - Width) TryVisit(k + Width, level[k], ref count);
                }
                int reached = 0, blocked = 0;
                var issues = new List<string>();
                for (int i = 0; i < Targets.GetLength(0); i++)
                {
                    int k = Cell(Targets[i, 0], Targets[i, 1]);
                    if (visited[k] == 2) reached++;
                    else issues.Add($"未到達 ({Targets[i,0]}, {Targets[i,1]})");
                }
                for (int i = 0; i < Barriers.GetLength(0); i++)
                {
                    int k = Cell(Barriers[i, 0], Barriers[i, 1]);
                    if (visited[k] == 1 || float.IsNaN(level[k])) blocked++;
                    else issues.Add($"通過可能 ({Barriers[i,0]}, {Barriers[i,1]})");
                }
                r.Note($"半径 {radius:F2} m / 高さ {height:F2} m  到達 {reached}/{Targets.GetLength(0)}  境界 {blocked}/{Barriers.GetLength(0)}  面積 約 {count * Step * Step:F1} m²");
                if (issues.Count > 0) r.Fail(string.Join("  ", issues));
            }
        }
    }
}
#endif
