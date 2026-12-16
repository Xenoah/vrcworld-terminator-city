"""Write native Unity 2022.3 Built-in assets from the verified walkable scene buffers."""
import sys, json, shutil, hashlib, math, zlib, re
from pathlib import Path
from collections import defaultdict
import numpy as np
from scipy.spatial.transform import Rotation
from world_yaml import world_components
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'working'
PACKAGE=ROOT/'staging'
BASE=PACKAGE/'Assets'/'TerminatorCity'
SRC=ROOT/'src'
HEADER='%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n'
COMMON='''  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {fileID: 0}
  m_PrefabInstance: {fileID: 0}
  m_PrefabAsset: {fileID: 0}
'''
def n(x):
    return '0' if abs(x)<1.e-12 else '%.9g'%x
def vec(v,keys='xyzw'):
    return '{'+', '.join(f'{a}: {n(b)}' for a,b in zip(keys,v))+'}'
def pos(v):return np.array(v)*[1,1,-1]
def quat(v):return np.array(v)*[-1,-1,1,1]
def fid(x):return '{fileID: '+str(x)+'}'
def guid(path):return hashlib.sha256(('TCity.1/'+path).encode()).hexdigest()[:32]
def ref(path,x,typ=2):return '{fileID: '+str(x)+', guid: '+guid(path)+', type: '+str(typ)+'}'
def put(path,content,importer='DefaultImporter',body='',mainID=0,folder=False):
    dest=BASE/path
    if folder:dest.mkdir(parents=True,exist_ok=True)
    else:
        dest.parent.mkdir(parents=True,exist_ok=True)
        if type(content)==bytes:dest.write_bytes(content)
        else:dest.write_text(content)
    header='fileFormatVersion: 2\nguid: '+guid(path)+'\n'
    if folder:header+='folderAsset: yes\n'
    if mainID:
        body+='  mainObjectFileID: '+str(mainID)+'\n'
        importer='NativeFormatImporter'
    Path(str(dest)+'.meta').write_text(header+importer+':\n  externalObjects: {}\n'+body+'  userData: \n  assetBundleName: \n  assetBundleVariant: \n')
def png(path):
    name=path.stem
    depth=name in ('light','palette','reflections'); label=name=='glyph'
    d=f'''  serializedVersion: 12
  mipmaps:
    mipMapMode: 0
    enableMipMap: {int(not depth)}
    sRGBTexture: {int(not depth)}
    linearTexture: {int(depth)}
    fadeOut: 0
    borderMipMap: 0
    mipMapsPreserveCoverage: {int(label)}
    alphaTestReferenceValue: 0.45
    mipMapFadeDistanceStart: 1
    mipMapFadeDistanceEnd: 3
  isReadable: 0
  swizzle: 50462976
  ignorePngGamma: {int(depth)}
  applyGammaDecoding: {int(not depth)}
  streamingMipmaps: 0
  textureFormat: 1
  maxTextureSize: 8192
  textureSettings:
    serializedVersion: 2
    filterMode: {1 if name=='reflections' else 0 if depth else 2}
    aniso: {0 if depth else 4}
    mipBias: 0
    wrapU: {int(depth)}
    wrapV: {int(depth)}
    wrapW: 0
  nPOTScale: 0
  compressionQuality: 80
  spriteMode: 0
  alphaUsage: {int(label)}
  alphaIsTransparency: {int(label)}
  textureType: 0
  textureShape: 1
  platformSettings:
  - serializedVersion: 3
    buildTarget: DefaultTexturePlatform
    maxTextureSize: 8192
    resizeAlgorithm: 0
    textureFormat: -1
    textureCompression: {0 if depth or label else 1}
    compressionQuality: 80
    crunchedCompression: 0
    allowsAlphaSplitting: 0
    overridden: 0
    androidETC2FallbackOverride: 0
    forceMaximumCompressionQuality_BC6H_BC7: 0
'''
    put('Maps/'+path.name,path.read_bytes(),'TextureImporter',d)
def decode(raw,b):
    i=b['offset'];vc=b['vc'];tc=b['tc']
    def read(d,N):
        nonlocal i
        out=np.frombuffer(raw,dtype=d,count=N,offset=i);i+=out.nbytes
        return out
    v=read('<f',vc*3).reshape(-1,3)
    normal=read('i1',vc*3).reshape(-1,3).astype('f')/127
    lighting=read('u1',vc*4).reshape(-1,4)
    uv=read('<i',vc*2).reshape(-1,2).astype('f')/8192
    uv=np.column_stack([uv,(read('u1',vc).astype('f')+.5)/128.])
    t=read('<u4',tc*3).reshape(-1,3)
    return v,normal,lighting,uv,t
def meshAsset(raw,meta,name):
    v,norm,lighting,uv,t=decode(raw,meta)
    vc=len(v);tc=len(t)
    data=np.empty(vc,dtype=[('p','<f4',3),('n','<f4',3),('c','u1',4),('uv','<f4',3)])
    data['p']=pos(v);data['n']=pos(norm);data['c']=lighting;data['uv']=uv
    large=vc>=65535
    indices=t[:,::-1].astype('<u4' if large else '<u2')
    center=pos(.5*(v.max(0)+v.min(0)))
    ext=.5*(v.max(0)-v.min(0))+.002
    y=HEADER+'--- !u!43 &4300000\nMesh:\n'+COMMON+f'''  m_Name: {name}
  serializedVersion: 11
  m_SubMeshes:
  - serializedVersion: 2
    firstByte: 0
    indexCount: {3*tc}
    topology: 0
    baseVertex: 0
    firstVertex: 0
    vertexCount: {vc}
    localAABB:
      m_Center: {vec(center)}
      m_Extent: {vec(ext)}
  m_Shapes:
    vertices: []
    shapes: []
    channels: []
    fullWeights: []
  m_BindPose: []
  m_BoneNameHashes:
  m_RootBoneNameHash: 0
  m_BonesAABB: []
  m_VariableBoneCountWeights:
    m_Data:
  m_MeshCompression: 0
  m_IsReadable: 0
  m_KeepVertices: 0
  m_KeepIndices: 0
  m_IndexFormat: {int(large)}
  m_IndexBuffer: {indices.tobytes().hex()}
  m_VertexData:
    serializedVersion: 3
    m_VertexCount: {vc}
    m_Channels:
'''
    for offset,fmt,dim in [(0,0,3),(12,0,3),(0,0,0),(24,2,4),(28,0,3)]+[(0,0,0)]*9:
        y+=f'    - stream: 0\n      offset: {offset}\n      format: {fmt}\n      dimension: {dim}\n'
    y+=f'    m_DataSize: {data.nbytes}\n    _typelessdata: {data.tobytes().hex()}\n  m_CompressedMesh:\n'
    for field in ['Vertices','UV','Normals','Tangents','Weights','NormalSigns','TangentSigns','FloatColors','BoneIndices','Triangles']:
        y+=f'    m_{field}:\n      m_NumItems: 0\n'
        if field in ('Vertices','UV','Normals','Tangents','FloatColors'):y+='      m_Range: 0\n      m_Start: 0\n'
        y+='      m_Data:\n      m_BitSize: 0\n'
    y+=f'''    m_UVInfo: 0
  m_LocalAABB:
    m_Center: {vec(center)}
    m_Extent: {vec(ext)}
  m_MeshUsageFlags: 0
  m_CookingOptions: 30
  m_BakedConvexCollisionMesh:
  m_BakedTriangleCollisionMesh:
  m_MeshMetrics[0]: 1
  m_MeshMetrics[1]: 1
  m_MeshOptimizationFlags: 1
  m_StreamData:
    serializedVersion: 2
    offset: 0
    size: 0
    path:
'''
    path='Meshes/'+name+'.asset';put(path,y,mainID=4300000)
    return ref(path,4300000)
def material(m,world):
    name=m['id'];path='Materials/'+name+'.mat'
    color=[i/255 for i in bytes.fromhex(m['color'][1:])]+[1]
    glass=m['opacity']<1;glyph=m['tex']=='glyph'
    uniforms=dict(_Metal=m['metal'],_Rough=m['rough'],_Emission=m['emission'],_Glyph=int(glyph),_Planet=int(name=='earth'),
        _Bump={'weave':.032,'calf':.043,'fines':.118,'grating':.245,'gold':.16,'deck':.08,'alloy':.025,'wood':.08}.get(m['tex'],0),
        _Opacity=m['opacity'],_Cull=2,_ZWrite=int(not glass),_SrcBlend=5 if glass else 1,_DstBlend=10 if glass else 0)
    vectors=dict(_Color=color,_AxisU=world['axisU']+[0],_AxisV=world['axisV']+[0],_Sun=world['sun']+[0],_Centre=world['origin']+[world['extent']])
    y=HEADER+'--- !u!21 &2100000\nMaterial:\n  serializedVersion: 8\n'+COMMON+f'''  m_Name: {name}
  m_Shader: {ref("LunarSurface.shader",4800000,3)}
  m_Parent: {{fileID: 0}}
  m_ModifiedSerializedProperties: 0
  m_ValidKeywords: []
  m_InvalidKeywords: []
  m_LightmapFlags: 4
  m_EnableInstancingVariants: 0
  m_DoubleSidedGI: 0
  m_CustomRenderQueue: {3000 if glass else 2450 if glyph else -1}
  stringTagMap: {('{RenderType: Transparent}' if glass else '{}')}
  disabledShaderPasses: []
  m_LockedProperties:
  m_SavedProperties:
    serializedVersion: 3
    m_TexEnvs:
'''
    for prop,tex in [('_MainTex',m['tex']),('_SunAtlas','light'),('_Palette','palette'),('_Reflections','reflections')]:
        y+=f'''    - {prop}:
        m_Texture: {ref("Maps/"+tex+".png",2800000,3) if tex else fid(0)}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
'''
    y+='    m_Ints: []\n    m_Floats:\n'+''.join(f'    - {k}: {n(v)}\n' for k,v in uniforms.items())
    y+='    m_Colors:\n'+''.join(f'    - {k}: {vec(v,"rgba")}\n' for k,v in vectors.items())+'  m_BuildTextureStacks: []\n'
    put(path,y,mainID=2100000)
    return ref(path,2100000)
def camera():
    return '''  m_Enabled: 1
  serializedVersion: 2
  m_ClearFlags: 2
  m_BackGroundColor: {r: 0, g: 0, b: 0, a: 1}
  m_projectionMatrixMode: 1
  m_GateFitMode: 2
  m_FOVAxisMode: 0
  m_Iso: 200
  m_ShutterSpeed: 0.005
  m_Aperture: 16
  m_FocusDistance: 10
  m_FocalLength: 50
  m_BladeCount: 5
  m_Curvature: {x: 2, y: 11}
  m_BarrelClipping: 0.25
  m_Anamorphism: 0
  m_SensorSize: {x: 36, y: 24}
  m_LensShift: {x: 0, y: 0}
  m_NormalizedViewPortRect:
    serializedVersion: 2
    x: 0
    y: 0
    width: 1
    height: 1
  near clip plane: 0.05
  far clip plane: 2200
  field of view: 58
  orthographic: 0
  orthographic size: 5
  m_Depth: -1
  m_CullingMask:
    serializedVersion: 2
    m_Bits: 4294967295
  m_RenderingPath: -1
  m_TargetTexture: {fileID: 0}
  m_TargetDisplay: 0
  m_TargetEye: 3
  m_HDR: 1
  m_AllowMSAA: 1
  m_AllowDynamicResolution: 0
  m_ForceIntoRT: 0
  m_OcclusionCulling: 1
  m_StereoConvergence: 10
  m_StereoSeparation: 0.022
'''
def sunlight():
    return '''  m_Enabled: 1
  serializedVersion: 10
  m_Type: 1
  m_Shape: 0
  m_Color: {r: 1, g: 0.961, b: 0.902, a: 1}
  m_Intensity: 1.25
  m_Range: 10
  m_SpotAngle: 30
  m_InnerSpotAngle: 21.8
  m_CookieSize: 10
  m_Shadows:
    m_Type: 1
    m_Resolution: -1
    m_CustomResolution: -1
    m_Strength: 0.96
    m_Bias: 0.018
    m_NormalBias: 0.19
    m_NearPlane: 0.13
    m_UseCullingMatrixOverride: 0
  m_Cookie: {fileID: 0}
  m_DrawHalo: 0
  m_Flare: {fileID: 0}
  m_RenderMode: 0
  m_CullingMask:
    serializedVersion: 2
    m_Bits: 4294967295
  m_RenderingLayerMask: 1
  m_Lightmapping: 4
  m_LightShadowCasterMode: 0
  m_AreaSize: {x: 1, y: 1}
  m_BounceIntensity: 1
  m_ColorTemperature: 6570
  m_UseColorTemperature: 0
  m_BoundingSphereOverride: {x: 0, y: 0, z: 0, w: 0}
  m_UseBoundingSphereOverride: 0
  m_UseViewFrustumForShadowCasterCull: 1
  m_ShadowRadius: 0
  m_ShadowAngle: 0
'''
def rendering(light):
    return '''--- !u!104 &2
RenderSettings:
  m_ObjectHideFlags: 0
  serializedVersion: 9
  m_Fog: 0
  m_FogColor: {r: 0, g: 0, b: 0, a: 1}
  m_FogMode: 3
  m_FogDensity: 0.01
  m_LinearFogStart: 0
  m_LinearFogEnd: 300
  m_AmbientSkyColor: {r: 0.19, g: 0.21, b: 0.25, a: 1}
  m_AmbientEquatorColor: {r: 0.24, g: 0.26, b: 0.28, a: 1}
  m_AmbientGroundColor: {r: 0.34, g: 0.32, b: 0.30, a: 1}
  m_AmbientIntensity: 1
  m_AmbientMode: 1
  m_SubtractiveShadowColor: {r: 0.09, g: 0.11, b: 0.14, a: 1}
  m_SkyboxMaterial: {fileID: 0}
  m_HaloStrength: 0
  m_FlareStrength: 0
  m_FlareFadeSpeed: 3
  m_HaloTexture: {fileID: 0}
  m_SpotCookie: {fileID: 0}
  m_DefaultReflectionMode: 0
  m_DefaultReflectionResolution: 128
  m_ReflectionBounces: 1
  m_ReflectionIntensity: 0.42
  m_CustomReflection: {fileID: 0}
  m_Sun: '''+fid(light)+'''
  m_IndirectSpecularColor: {r: 0.05, g: 0.05, b: 0.06, a: 1}
  m_UseRadianceAmbientProbe: 0
'''
def renderer(material_ref,casts):
    return f'''  m_Enabled: 1
  m_CastShadows: {int(casts)}
  m_ReceiveShadows: 1
  m_DynamicOccludee: 1
  m_StaticShadowCaster: 0
  m_MotionVectors: 0
  m_LightProbeUsage: 0
  m_ReflectionProbeUsage: 0
  m_RayTracingMode: 0
  m_RayTraceProcedural: 0
  m_RenderingLayerMask: 1
  m_RendererPriority: 0
  m_Materials:
  - {material_ref}
  m_StaticBatchInfo:
    firstSubMesh: 0
    subMeshCount: 0
  m_StaticBatchRoot: {{fileID: 0}}
  m_ProbeAnchor: {{fileID: 0}}
  m_LightProbeVolumeOverride: {{fileID: 0}}
  m_ScaleInLightmap: 1
  m_ReceiveGI: 1
  m_PreserveUVs: 0
  m_IgnoreNormalsForChartDetection: 0
  m_ImportantGI: 0
  m_StitchLightmapSeams: 0
  m_SelectedEditorRenderState: 3
  m_MinimumChartSize: 4
  m_AutoUVMaxDistance: 0.5
  m_AutoUVMaxAngle: 89
  m_LightmapParameters: {{fileID: 0}}
  m_SortingLayerID: 0
  m_SortingLayer: 0
  m_SortingOrder: 0
  m_AdditionalVertexStreams: {{fileID: 0}}
'''
def box(size):
    return '''  m_Material: {fileID: 0}
  m_IncludeLayers:
    serializedVersion: 2
    m_Bits: 0
  m_ExcludeLayers:
    serializedVersion: 2
    m_Bits: 0
  m_LayerOverridePriority: 0
  m_IsTrigger: 0
  m_ProvidesContacts: 0
  m_Enabled: 1
  serializedVersion: 3
  m_Size: '''+vec(size)+'''
  m_Center: {x: 0, y: 0, z: 0}
'''
def curve_data(node):
    a=node['anim'];r=a['axis'].startswith('r');axis='xyz'.index(a['axis'][-1])
    scale=([-1,-1,1] if r else [1,1,-1])[axis]
    if r:
        base=Rotation.from_quat(quat(node['q'])).as_rotvec(degrees=True)
        assert np.abs(np.delete(base,axis)).max()<1e-5,(base,axis)
    else:base=pos(node['p'])
    times,values=np.array(a['keys']).T
    v=np.repeat(base[None,:],len(times),axis=0).astype(float)
    v[:,axis]+=values*scale
    tin=np.zeros_like(v);tout=np.zeros_like(v)
    if a['mode']=='linear':
        dv=np.diff(values)/np.diff(times)*scale
        tin[:,axis]=np.r_[dv[0],dv]
        tout[:,axis]=np.r_[dv,dv[-1]]
    elif isinstance(a['mode'],list):tin[:,axis]=tout[:,axis]=np.array(a['mode'])*scale
    return r,list(zip(times,v,tin,tout))
def keys_yaml(data,axis=None):
    def format(v):return vec(v) if axis is None else n(v[axis])
    w=format([1/3]*3)
    txt='      serializedVersion: 2\n      m_Curve:'+('\n' if data else ' []\n')
    for time,value,tin,tout in data:
        txt+=f'''      - serializedVersion: 3
        time: {n(time)}
        value: {format(value)}
        inSlope: {format(tin)}
        outSlope: {format(tout)}
        tangentMode: 0
        weightedMode: 0
        inWeight: {w}
        outWeight: {w}
'''
    return txt+'      m_PreInfinity: 2\n      m_PostInfinity: 2\n      m_RotationOrder: 4\n'
def clip(name,joints):
    xyz=[[],[]];editor='';aliases='';bind=['',''];duration=None
    paths=set()
    for path,b in joints:
        assert path not in paths;paths.add(path)
        r,points=curve_data(b)
        if duration is None:duration=points[-1][0]
        assert abs(points[-1][0]-duration)<1e-5
        xyz[r].append('  - curve:\n'+keys_yaml(points)+f'    path: {path}\n')
        bind[r]+=f'''    - serializedVersion: 2
      path: {zlib.crc32(path.encode())}
      attribute: {4 if r else 1}
      script: {{fileID: 0}}
      typeID: 4
      customType: {4 if r else 0}
      isPPtrCurve: 0
      isIntCurve: 0
      isSerializeReferenceCurve: 0
'''
        for i,letter in enumerate('xyz'):
            def editorCurve(pp,attr,flags):
                return '  - serializedVersion: 2\n    curve:\n'+keys_yaml(pp,i)+f'''    attribute: {attr}.{letter}
    path: {path}
    classID: 4
    script: {{fileID: 0}}
    flags: {flags}
'''
            editor+=editorCurve(points,'localEulerAnglesRaw' if r else 'm_LocalPosition',0 if r else 16)
            if r:aliases+=editorCurve([],'m_LocalEulerAngles',0)
    y=HEADER+'--- !u!74 &7400000\nAnimationClip:\n'+COMMON+f'''  m_Name: {name}
  serializedVersion: 7
  m_Legacy: 0
  m_Compressed: 0
  m_UseHighQualityCurve: 1
  m_RotationCurves: []
  m_CompressedRotationCurves: []
'''
    for key,data in [('m_EulerCurves',xyz[1]),('m_PositionCurves',xyz[0])]:
        y+='  '+key+':'+('\n'+''.join(data) if data else ' []\n')
    y+='''  m_ScaleCurves: []
  m_FloatCurves: []
  m_PPtrCurves: []
  m_SampleRate: 60
  m_WrapMode: 0
  m_Bounds:
    m_Center: {x: 0, y: 0, z: 0}
    m_Extent: {x: 0, y: 0, z: 0}
  m_ClipBindingConstant:
    genericBindings:
'''+''.join(bind)+f'''    pptrCurveMapping: []
  m_AnimationClipSettings:
    serializedVersion: 2
    m_AdditiveReferencePoseClip: {{fileID: 0}}
    m_AdditiveReferencePoseTime: 0
    m_StartTime: 0
    m_StopTime: {n(duration)}
    m_OrientationOffsetY: 0
    m_Level: 0
    m_CycleOffset: 0
    m_HasAdditiveReferencePose: 0
    m_LoopTime: 1
    m_LoopBlend: 0
    m_LoopBlendOrientation: 0
    m_LoopBlendPositionY: 0
    m_LoopBlendPositionXZ: 0
    m_KeepOriginalOrientation: 0
    m_KeepOriginalPositionY: 1
    m_KeepOriginalPositionXZ: 0
    m_HeightFromFeet: 0
    m_Mirror: 0
  m_EditorCurves:
'''+editor+'  m_EulerEditorCurves:'+('\n'+aliases if aliases else ' []\n')+'  m_HasGenericRootTransform: 0\n  m_HasMotionFloatCurves: 0\n  m_Events: []\n'
    path='Motion/'+name+'.anim';put(path,y,mainID=7400000)
    return ref(path,7400000)
def animator(name,joints):
    motion=clip(name,joints)
    cm=COMMON.replace('m_ObjectHideFlags: 0','m_ObjectHideFlags: 1')
    y=HEADER+'--- !u!91 &9100000\nAnimatorController:\n'+COMMON+f'''  m_Name: {name}
  serializedVersion: 5
  m_AnimatorParameters: []
  m_AnimatorLayers:
  - serializedVersion: 5
    m_Name: Base Layer
    m_StateMachine: {{fileID: 110700000}}
    m_Mask: {{fileID: 0}}
    m_Motions: []
    m_Behaviours: []
    m_BlendingMode: 0
    m_SyncedLayerIndex: -1
    m_DefaultWeight: 1
    m_IKPass: 0
    m_SyncedLayerAffectsTiming: 0
    m_Controller: {{fileID: 9100000}}
--- !u!1102 &110200000
AnimatorState:
  serializedVersion: 6
'''+cm+f'''  m_Name: {name}
  m_Speed: 1
  m_CycleOffset: 0
  m_Transitions: []
  m_StateMachineBehaviours: []
  m_Position: {{x: 50, y: 50, z: 0}}
  m_IKOnFeet: 0
  m_WriteDefaultValues: 1
  m_Mirror: 0
  m_SpeedParameterActive: 0
  m_MirrorParameterActive: 0
  m_CycleOffsetParameterActive: 0
  m_TimeParameterActive: 0
  m_Motion: {motion}
  m_Tag:
  m_SpeedParameter:
  m_MirrorParameter:
  m_CycleOffsetParameter:
  m_TimeParameter:
--- !u!1107 &110700000
AnimatorStateMachine:
  serializedVersion: 6
'''+cm+'''  m_Name: Base Layer
  m_ChildStates:
  - serializedVersion: 1
    m_State: {fileID: 110200000}
    m_Position: {x: 350, y: 120, z: 0}
  m_ChildStateMachines: []
  m_AnyStateTransitions: []
  m_EntryTransitions: []
  m_StateMachineTransitions: {}
  m_StateMachineBehaviours: []
  m_AnyStatePosition: {x: 50, y: 20, z: 0}
  m_EntryPosition: {x: 50, y: 120, z: 0}
  m_ExitPosition: {x: 800, y: 120, z: 0}
  m_ParentStateMachinePosition: {x: 800, y: 20, z: 0}
  m_DefaultState: {fileID: 110200000}
'''
    path='Motion/'+name+'.controller';put(path,y,mainID=9100000)
    return f'''  m_Enabled: 1
  m_Avatar: {{fileID: 0}}
  m_Controller: {ref(path,9100000)}
  m_CullingMode: 0
  m_UpdateMode: 0
  m_ApplyRootMotion: 0
  m_LinearVelocityBlending: 0
  m_StabilizeFeet: 0
  m_WarningMessage:
  m_HasTransformHierarchy: 1
  m_AllowConstantClipSamplingOptimization: 1
  m_KeepAnimatorStateOnDisable: 0
  m_WriteDefaultValuesOnDisable: 0
'''
class Scene:
    def __init__(self):self.uid=1000;self.objects=[];self.components=[];self.roots=[];self.counter=0
    def id(self):self.uid+=1;return self.uid
    def go(self,name,parent=None,p=(0,0,0),q=(0,0,0,1),tag='Untagged'):
        o={'id':self.id(),'tr':self.id(),'name':name,'tag':tag,'p':p,'q':q,'kids':[],'components':[],'parent':parent['tr'] if parent else 0}
        self.objects.append(o);(parent['kids'] if parent else self.roots).append(o['tr']);return o
    def component(self,o,c,typ,body):
        uid=self.id();o['components'].append(uid)
        v='  serializedVersion: 5\n' if c==95 else ''
        self.components.append(f'--- !u!{c} &{uid}\n{typ}:\n'+v+COMMON+'  m_GameObject: '+fid(o['id'])+'\n'+body)
        return uid
    def text(self,light):
        y=HEADER+rendering(light)
        for o in self.objects:
            y+='--- !u!1 &'+str(o['id'])+'\nGameObject:\n'+COMMON+'  serializedVersion: 6\n  m_Component:\n'
            y+=''.join('  - component: '+fid(i)+'\n' for i in [o['tr']]+o['components'])
            y+=f'''  m_Layer: 0
  m_Name: {json.dumps(o['name'])}
  m_TagString: {o['tag']}
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 0
  m_IsActive: 1
--- !u!4 &{o['tr']}
Transform:
'''+COMMON+f'''  m_GameObject: {fid(o['id'])}
  serializedVersion: 2
  m_LocalRotation: {vec(o['q'])}
  m_LocalPosition: {vec(o['p'])}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children:'''
            y+=('\n'+''.join(f'  - {fid(i)}\n' for i in o['kids'])) if o['kids'] else ' []\n'
            y+='  m_Father: '+fid(o['parent'])+'\n  m_LocalEulerAnglesHint: {x: 0, y: 0, z: 0}\n'
        return y+''.join(self.components)+'--- !u!1660057539 &9223372036854775807\nSceneRoots:\n  m_ObjectHideFlags: 0\n  m_Roots:\n'+''.join(f'  - {fid(i)}\n' for i in self.roots)
def export():
    data=json.loads((WORK/'runtime'/'world.json').read_text());raw=(WORK/'runtime'/'world.bin').read_bytes()
    for d in ['.','Materials','Meshes','Maps','Motion']:put(d,'',folder=True)
    put('LunarSurface.shader',(SRC/'LunarSurface.shader').read_bytes(),'ShaderImporter','  defaultTextures: []\n  nonModifiableTextures: []\n  preprocessorOverride: 0\n')
    for x in sorted((WORK/'maps').glob('*.png')):png(x)
    s=Scene()
    vrc=s.go('VRCWorld')
    spawn=s.go('Arrival - Observatory',p=(0,.09,2.69))
    camera_obj=s.go('Main Camera',p=(0,1.62,2.69),tag='MainCamera')
    s.component(camera_obj,20,'Camera',camera())
    descriptor=s.id();manager=s.id();vrc['components'].extend([descriptor,manager])
    s.components.append(world_components(vrc['id'],descriptor,manager,spawn['tr'],camera_obj['id']))
    Z=-pos(data['sun']);X=np.cross([0,1,0],Z);X/=np.linalg.norm(X);Y=np.cross(Z,X)
    so=s.go('Sun - grazing incidence',p=(0,15,0),q=Rotation.from_matrix(np.column_stack([X,Y,Z])).as_quat())
    sun_id=s.component(so,108,'Light',sunlight())
    root=s.go('Terminator City')
    materials={};groups=[]
    def make_node(b,parent,path=None,joints=None):
        current=s.go(b['name'],parent,pos(b['p']),quat(b['q']))
        if b['anim']:joints.append((path,b))
        for o in b['mesh']:
            m=o['mat'];mid=m['id']
            if mid not in materials:materials[mid]=material(m,data)
            s.counter+=1;name='TC_%04d_%s'%(s.counter,mid)
            obj=s.go(mid,current)
            s.component(obj,33,'MeshFilter','  m_Mesh: '+meshAsset(raw,o,name)+'\n')
            casts=mid not in ('glass','earth') and m['tex']!='glyph' and b['name']!='terrain'
            s.component(obj,23,'MeshRenderer',renderer(materials[mid],casts))
        for boxdef in b['solids']:
            obj=s.go(boxdef['name'],current,pos(boxdef['p']),quat(boxdef['q']))
            s.component(obj,65,'BoxCollider',box(boxdef['size']))
        if joints is not None:
            for kid in b['kids']:make_node(kid,current,path+'/'+kid['name'],joints)
        else:
            by_duration=defaultdict(list)
            for kid in b['kids']:by_duration[kid['anim']['keys'][-1][0]].append(kid)
            for dur,kids in by_duration.items():
                name=b['name'].title()+'_'+n(dur).replace('.','_')+'s'
                control=s.go(name,current);j=[]
                for kid in kids:make_node(kid,control,kid['name'],j)
                s.component(control,95,'Animator',animator(name,j))
                groups.append([name,len(j)])
        return current
    for b in data['nodes']:make_node(b,root)
    put('TerminatorCity.unity',s.text(sun_id))
    print('Unity native files',len(s.objects),'objects',len(materials),'materials',s.counter,'meshes',groups)
if __name__=='__main__':export()
