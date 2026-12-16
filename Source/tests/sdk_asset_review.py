"""Read-only independent check against VRChat SDK 3.10.7 package ZIPs.
Usage (Source directory, official Base & Worlds files obtained separately):
    python tests/sdk_asset_review.py ../Assets/TerminatorCity BASE.zip WORLDS.zip
Nothing is built, installed or executed from the ZIPs. Requires PyYAML and NumPy.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import zipfile
import zlib
import numpy as np
import yaml

BASE_SHA = "da629dd08857007ad8f1dcb26938a17a9d673a74b6a3f664f384f3e17f352171"
WORLD_SHA = "be95c256bd98693cd64e3d5735dbe528f82cdd7f25308e07199350c788417aff"
DESCRIPTOR = "VRC.SDK3.Components.VRCSceneDescriptor"
MANAGER = "VRC.Core.PipelineManager"
WORLD_TYPES = "Runtime/VRCSDK/Dependencies/VRChat/Scripts/Validation/WorldValidation.cs"
BASE_BUILDER = "Editor/VRCSDK/Dependencies/VRChat/ControlPanel/VRCSdkControlPanelBuilder.cs"
WORLD_BUILDER = "Editor/VRCSDK/SDK3/VRCSdkControlPanelWorldBuilder.cs"
CLIENTSIM = "Integrations/ClientSim/Runtime/System/ClientSimSceneManager.cs"
SAMPLE = "Editor/VRCSDK/SDK3/VRCDefaultWorldScene.unity"
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def read_yaml(data):
    return yaml.load(data, Loader=getattr(yaml, 'CSafeLoader', yaml.SafeLoader))
def parse_unity(data):
    objects = {}
    entries = re.split(r'(?m)^--- !u!\d+ &(-?\d+)\s*$', data)
    for uid, body in zip(entries[1::2],entries[2::2]):
        assert int(uid) not in objects
        objects[int(uid)] = next(iter(read_yaml(body).items()))
    return objects
def verify(assets, base, worlds):
    assert digest(base)==BASE_SHA and digest(worlds)==WORLD_SHA
    scene = assets/'TerminatorCity.unity'
    doc = parse_unity(scene.read_text(encoding='utf-8-sig'))
    def item(ref):return doc[ref['fileID']][1]
    def tr(g):return item(g['m_Component'][0]['component'])
    def go(t):return item(t['m_GameObject'])
    with zipfile.ZipFile(base) as b, zipfile.ZipFile(worlds) as w:
        for z, name in [(b, 'base'), (w, 'worlds')]:
            info=json.loads(z.read('package.json'))
            assert info['name']=='com.vrchat.'+name and info['version']=='3.10.7'
        common=b.read(WORLD_TYPES).decode('utf-8-sig')
        builder=b.read(BASE_BUILDER).decode('utf-8-sig')
        validation=w.read(WORLD_BUILDER).decode('utf-8-sig')
        sim=w.read(CLIENTSIM).decode('utf-8-sig')
        example=w.read(SAMPLE).decode('utf-8-sig')
        lookup={}
        for z, plugin, script in [(b, 'VRCCore-Editor', MANAGER), (w,'VRCSDK3', DESCRIPTOR)]:
            guid=read_yaml(z.read('Runtime/VRCSDK/Plugins/'+plugin+'.dll.meta'))['guid']
            fid,=re.findall(r'm_Script: \{fileID: (-?\d+), guid: '+guid+r', type: 3\}',example)
            lookup[guid, int(fid)] = script
    listed={}
    for section in ['Common','Sdk3']:
        group=re.search(r'ComponentTypeWhiteList'+section+r'\s*=\s*new string\[\]\s*\{(.*?)\};', common, re.S)
        for m in re.finditer(r'(?m)^\s*"([^"]+)"', group[1]):
            line=common.count('\n',0,group.start(1)+m.start(1))+1
            listed[m[1]]=line
    scripts={}
    components=Counter()
    for kind, obj in doc.values():
        if kind!='GameObject':continue
        assert obj['m_IsActive'] and obj['m_Layer']==0
        for c in obj['m_Component']:
            cname, component=doc[c['component']['fileID']]
            assert go(component) is obj and component.get('m_Enabled',1)==1
            if cname=='MonoBehaviour':
                ref=component['m_Script']
                assert ref['type']==3
                full=lookup[ref['guid'],ref['fileID']]
                assert full not in scripts
                scripts[full]=component
            else:full='UnityEngine.'+cname
            assert full in listed,full
            components[full]+=1
    descriptor=scripts[DESCRIPTOR]
    assert go(descriptor) is go(scripts[MANAGER]) and not scripts[MANAGER].get('blueprintId')
    spawn,=descriptor['spawns']
    transform=item(spawn)
    assert not transform['m_Father']['fileID']
    xyz=transform['m_LocalPosition']
    limit=float(re.search(r'WORLD_MAX_SPAWN_OFFSET\s*=\s*([\d.]+)f',validation)[1])
    assert max(abs(xyz[a]) for a in 'xyz')<limit and xyz['y']>=descriptor['RespawnHeightY']
    camera,=[obj for kind,obj in doc.values() if kind=='Camera']
    assert go(camera) is item(descriptor['ReferenceCamera']) and not tr(go(camera))['m_Children']
    assert '_descriptor.ReferenceCamera.GetComponent<Camera>()' in sim
    assert 'camera.farClipPlane = refCamera.farClipPlane;' in sim
    assert 'camera.clearFlags = refCamera.clearFlags;' in sim
    assert 'camera.backgroundColor = refCamera.backgroundColor;' in sim
    assert 'refCamera.gameObject.SetActive(false)' in sim
    assert camera['m_ClearFlags']==2 and [camera['m_BackGroundColor'][k] for k in 'rgb']==[0,0,0]
    assert 0.01<=camera['near clip plane']<=0.05 and camera['far clip plane']>=2000
    assert '#if UNITY_ANDROID || UNITY_IOS' in validation and 'WorldValidation.FindIllegalShaders(go)' in validation.split('#if UNITY_ANDROID || UNITY_IOS')[-1].split('#endif')[0]
    assert 'importer.mipmapFilter != TextureImporterMipFilter.BoxFilter || !importer.mipmapEnabled' in builder
    assert '_builder.OnGUIInformation(scene, $"This scene uses textures' in validation
    maxsize=int(re.search(r'MAX_SDK_TEXTURE_SIZE\s*=\s*(\d+)',builder)[1])
    box=[]
    for p in sorted((assets/'Maps').glob('*.png.meta')):
        imp=read_yaml(p.read_bytes())['TextureImporter']
        assert max(imp['maxTextureSize'],imp['platformSettings'][0]['maxTextureSize'])<=maxsize
        if imp['mipmaps']['enableMipMap'] and imp['mipmaps']['mipMapMode']==0:
            box.append(p.name[:-5])
    def paths(t, prefix=''):
        for ref in t['m_Children']:
            child=item(ref)
            key=prefix+go(child)['m_Name']
            yield key
            yield from paths(child,key+'/')
    pathcounts={}
    for kind, anim in doc.values():
        if kind!='Animator':continue
        children=list(paths(tr(go(anim))))
        hashes=set(zlib.crc32(key.encode('utf-8')) for key in children)
        assert len(hashes)==len(children)
        pathcounts[go(anim)['m_Name']]=len(children)
    converted=0
    for f in sorted((assets/'Meshes').glob('*.asset')):
        buf=bytes.fromhex(re.search('_typelessdata: ([0-9a-f]+)',f.read_text())[1])
        z=np.frombuffer(buf,dtype='<f4').reshape(-1,10)[:,9]
        assert ((0<z)&(z<1)).all() and np.array_equal(z,z.astype(np.float16))
        converted+=z.size
    return dict(scene_sha256=digest(scene),sdk='3.10.7',base_sha256=BASE_SHA,worlds_sha256=WORLD_SHA,
        world_validation_file=WORLD_TYPES,
        components={key:dict(instances=n,validation_source_line=listed[key]) for key,n in sorted(components.items())},
        total_components=sum(components.values()),spawn=xyz,spawn_abs_max_exclusive=limit,
        respawn_plane_y=descriptor['RespawnHeightY'],camera_clips=[camera['near clip plane'], camera['far clip plane']],
        camera_children=0, unambiguous_animator_child_paths=pathcounts,
        palette_vertex_indices_exact_in_float16=converted,
        max_texture_size_limit=maxsize,possible_sdk_information_box_mipmap=box,
        scope='Static PC scene checks only. No Unity import, shader rendering, ClientSim, PhysX, SDK build or actual VRChat test.')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ['assets','base','worlds']:p.add_argument(name,type=Path)
    args=p.parse_args()
    print(json.dumps(verify(args.assets,args.base,args.worlds),indent=2))
