"""Generate the SDK component records for a new scene. No SDK files required.
All parameters refer to objects elsewhere in the same file, except respawn_y.
Attach both descriptor and manager to the supplied world_go's m_Component list.
"""
import math


def world_components(world_go, descriptor, manager, spawn_transform, camera_go, respawn_y=-12):
    ids = (world_go, descriptor, manager, spawn_transform, camera_go)
    if not all(isinstance(x, int) and 0 < x < 2**63 for x in ids) or len(set(ids)) != len(ids):
        raise ValueError("Each reference requires a separate, positive fileID.")
    if not math.isfinite(respawn_y):
        raise ValueError("Invalid respawn height.")
    def record(component_id, script_id, guid):
        return f"""--- !u!114 &{component_id}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {world_go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: {script_id}, guid: {guid}, type: 3}}
  m_Name:
  m_EditorClassIdentifier:
"""
    scene = record(descriptor, -17141911, "661092b4961be7145bfbe56e1e62337b")
    scene += f"""  spawns:
  - {{fileID: {spawn_transform}}}
  spawnRadius: 0
  spawnOrder: 2
  spawnOrientation: 0
  ReferenceCamera: {{fileID: {camera_go}}}
  RespawnHeightY: {respawn_y:g}
  ObjectBehaviourAtRespawnHeight: 0
  ForbidUserPortals: 0
  interactThruLayers: 0
  autoSpatializeAudioSources: 0
  gravity: {{x: 0, y: -9.81, z: 0}}
  udonProducts: []
  DynamicPrefabs: []
  DynamicMaterials: []
  NetworkIDs: []
  portraitCameraPositionOffset: {{x: 0, y: 0, z: 0}}
  portraitCameraRotationOffset: {{x: 0, y: 1, z: 0, w: 0}}
  PlayerPersistence: []
  NavigationAreas: []
"""
    pipeline = record(manager, -1427037861, "4ecd63eff847044b68db9453ce219299")
    pipeline += """  launchedFromSDKPipeline: 0
  completedSDKPipeline: 0
  blueprintId:
  contentType: 1
  assetBundleUnityVersion:
  fallbackStatus: 0
"""
    return scene + pipeline


if __name__ == '__main__':
    print(world_components(100, 102, 103, 101, 200), end='')
