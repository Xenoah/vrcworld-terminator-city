#if UNITY_EDITOR
// Invoke from the editor scene generator on a fresh, isolated scene.
// No SDK dependency at compile time. No account, project settings or upload calls.
using System;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace TerminatorCity.Editor
{
    internal static class TerminatorCitySdk
    {
        const string Descriptor = "VRC.SDK3.Components.VRCSceneDescriptor";
        const string Manager = "VRC.Core.PipelineManager";

        static Type Resolve(string fullName)
        {
            var t = AppDomain.CurrentDomain.GetAssemblies()
                .Select(asm => asm.GetType(fullName, false))
                .FirstOrDefault(v => v != null && typeof(Component).IsAssignableFrom(v) && !v.IsAbstract);
            if (t == null)
                throw new InvalidOperationException("Install VRChat Worlds via Creator Companion and wait for Unity to compile. Missing " + fullName);
            return t;
        }

        static Component Existing(Scene scene, GameObject holder, Type type)
        {
            var found = scene.GetRootGameObjects()
                .SelectMany(root => root.GetComponentsInChildren(type, true))
                .Where(c => c != null).ToArray();
            if (found.Length > 1 || (found.Length == 1 && found[0].gameObject != holder))
                throw new InvalidOperationException("Conflicting scene component " + type.FullName);
            return found.FirstOrDefault();
        }

        static SerializedProperty Field(SerializedObject obj, string name)
        {
            return obj.FindProperty(name)
                ?? throw new InvalidOperationException("SDK property unavailable on " + obj.targetObject.GetType() + "." + name);
        }

        // Rebuild from a clean scene if stale references are present. Never silently
        // remove missing MonoBehaviours or overwrite an existing blueprint.
        public static void Configure(GameObject holder, Transform spawn, Camera camera, float respawnY = -12f)
        {
            if (!holder || !spawn || !camera || !holder.activeInHierarchy || !spawn.gameObject.activeInHierarchy)
                throw new ArgumentException("Provide the scene's world object, active spawn transform and reference camera.");
            Scene scene = holder.scene;
            if (EditorApplication.isPlayingOrWillChangePlaymode || SceneManager.sceneCount != 1 ||
                !scene.isLoaded || scene != SceneManager.GetActiveScene() ||
                camera.gameObject.scene != scene || spawn.gameObject.scene != scene ||
                camera.gameObject == holder || holder.transform.IsChildOf(camera.transform) ||
                spawn.IsChildOf(camera.transform) || spawn.position.y <= respawnY)
                throw new InvalidOperationException("Use one isolated world scene, a separate camera and a spawn above the respawn plane.");
            if (GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(holder) > 0)
                throw new InvalidOperationException("Restore the Worlds SDK, then reopen or regenerate this scene in a fresh project.");
            Type descriptor = Resolve(Descriptor), manager = Resolve(Manager);
            var d = Existing(scene, holder, descriptor);
            var p = Existing(scene, holder, manager);
            if (p && !string.IsNullOrEmpty(Field(new SerializedObject(p), "blueprintId").stringValue))
                throw new InvalidOperationException("This world already has a blueprint. Use a fresh project.");
            Undo.IncrementCurrentGroup();
            var group = Undo.GetCurrentGroup();
            Undo.SetCurrentGroupName("Configure TerminatorCity world");
            try
            {
                if (!d) d = Undo.AddComponent(holder, descriptor);
                // SDK inspectors may already have created this component.
                if (!p) p = holder.GetComponent(manager);
                if (!p) p = Undo.AddComponent(holder, manager);
                if (!p || !d) throw new InvalidOperationException("The SDK components could not be created.");
                var settings = new SerializedObject(d);
                var spawns = Field(settings, "spawns");
                spawns.arraySize = 1;
                spawns.GetArrayElementAtIndex(0).objectReferenceValue = spawn;
                Field(settings, "spawnRadius").floatValue = 0f;
                Field(settings, "ReferenceCamera").objectReferenceValue = camera.gameObject;
                Field(settings, "RespawnHeightY").floatValue = respawnY;
                settings.ApplyModifiedProperties();
                var pipeline = new SerializedObject(p);
                var contentType = Field(pipeline, "contentType");
                var worldIndex = contentType.propertyType == SerializedPropertyType.Enum
                    ? Array.FindIndex(contentType.enumNames, n => n.Equals("World", StringComparison.OrdinalIgnoreCase))
                    : -1;
                if (worldIndex >= 0) contentType.enumValueIndex = worldIndex;
                else contentType.intValue = 1;
                pipeline.ApplyModifiedProperties();
                if (Existing(scene, holder, descriptor) != d || Existing(scene, holder, manager) != p)
                    throw new InvalidOperationException("Expected exactly one pair of SDK components.");
                EditorSceneManager.MarkSceneDirty(scene);
                Undo.CollapseUndoOperations(group);
            }
            catch
            {
                Undo.RevertAllDownToGroup(group);
                throw;
            }
        }
    }
}
#endif
