"""Read-only static cross-checks of TerminatorCity native Unity assets, not a Unity runtime test.
Usage: python audit_native.py path/to/Assets/TerminatorCity [--buffers path/to/world_data_dir]
Requires numpy, scipy, Pillow, PyYAML and Python >=3.10. Never requires the SDK archives.
"""
import argparse, collections,hashlib,json,re,zlib
from pathlib import Path
import numpy as np
import yaml
from PIL import Image
from scipy.spatial.transform import Rotation
parser=argparse.ArgumentParser()
parser.add_argument('base',type=Path)
parser.add_argument('--buffers',type=Path)
args=parser.parse_args()
base=args.base
expectSDK={('661092b4961be7145bfbe56e1e62337b',-17141911),('4ecd63eff847044b68db9453ce219299',-1427037861),('661092b4961be7145bfbe56e1e62337b',1073094524)}
totals=collections.Counter()
warnings=[]
def warn(message):
    warnings.append(message)
def check(ok, *args):
    if not ok:raise ValueError(' '.join(map(str,args)))
def parse(text):
    return yaml.load(text,Loader=getattr(yaml,'CSafeLoader',yaml.SafeLoader))
def docs(text):
    chunks=re.split(r'^--- !u!(\d+) &(-?\d+)\s*$',text,flags=re.M)
    check(len(chunks)>1,'No Unity object in YAML')
    records={}
    for kind,id_,block in zip(chunks[1::3],chunks[2::3],chunks[3::3]):
        uid=int(id_)
        check(uid not in records and uid!=0,'Duplicate/null fileID',id_)
        name,obj=next(iter(parse(block).items()))
        records[uid]=(name,obj)
    return records
def arr(d,axes='xyz'):
    return np.array([float(d[i]) for i in axes],dtype=float)
def reference(link):
    return link['fileID']
def ext(link):
    return assets[link['guid']]
def only_doc(p):
    return next(iter(docs(p.read_text(encoding='utf-8-sig')).values()))[1]
def identifier(p):
    return meta[p]['guid']
assets={}
meta={}
type_code={'.mat':(2100000,2),'.asset':(4300000,2),'.anim':(7400000,2),'.controller':(9100000,2),'.png':(2800000,3),'.shader':(4800000,3),'.cs':(11500000,3)}
for p in sorted(base.rglob('*')):
    if p.suffix=='.meta':
        check(p.with_suffix('').exists(),'Orphan .meta',p)
        continue
    file=Path(str(p)+'.meta')
    check(file.exists(),'Missing .meta',p)
    obj=parse(file.read_text(encoding='utf-8-sig'))
    guid=obj['guid']
    check(re.fullmatch('[a-f0-9]{32}',str(guid)) and guid not in assets,'invalid GUID',p)
    assets[guid]=p
    meta[p]=obj
    if p.suffix in type_code and type_code[p.suffix][1]==2:
        check(obj['NativeFormatImporter']['mainObjectFileID']==type_code[p.suffix][0],'wrong mainObjectFileID',p)
    totals['meta']+=1
    if p.is_file():totals[p.suffix]+=1
def inspect(document,r,asset_path):
    if isinstance(document,dict):
        if 'fileID' in document:
            uid=reference(document)
            if 'guid' in document:
                g=document['guid']
                if (g,uid) in expectSDK:
                    check(document['type']==3,'Expected SDK type 3')
                    totals['SDK links']+=1
                else:
                    check(g in assets,'Missing GUID',g,asset_path)
                    check(type_code[assets[g].suffix]==(uid,document['type']),'Wrong reference type',document,asset_path)
                    totals['external links']+=1
            elif uid:
                check(uid in r,'Missing local ID',uid,asset_path)
                totals['local links']+=1
        else:
            for value in document.values():inspect(value,r,asset_path)
    elif isinstance(document,list):
        for item in document:inspect(item,r,asset_path)
all_records={}
for p in meta:
    if p.suffix in ('.mat','.controller','.anim','.unity'):
        r=docs(p.read_text(encoding='utf-8-sig'))
        for k,(name,obj) in r.items():
            inspect(obj,r,p)
        all_records[p]=r
    elif p.suffix=='.png':
        m=meta[p]['TextureImporter']
        with Image.open(p) as pic:
            pic.load()
            check(max(pic.size)<=m['platformSettings'][0]['maxTextureSize'],'Texture downsampled',p)
            if p.stem in ['glyph','light','palette']:
                check(m['nPOTScale']==0 and m['platformSettings'][0]['textureCompression']==0,'Scaling or compression of protected data',p)
            if p.stem=='light':
                check(m['mipmaps']['sRGBTexture']==0 and m['mipmaps']['enableMipMap']==0 and m['textureSettings']['filterMode']==0 and m['textureSettings']['wrapU']==1 and m['textureSettings']['wrapV']==1,'Depth atlas settings')
                check(pic.size[0]==pic.size[1] and set('RG')<=set(pic.getbands()),'Depth atlas shape')
                check('gamma' not in pic.info or m.get('ignorePngGamma'),'Possible gamma shift')
                totals['atlas bytes RGBA32 estimate']=int(np.prod(pic.size))*4
            if p.stem=='glyph':
                check(m['alphaUsage']==1 and 'A' in pic.getbands() and pic.getchannel('A').getextrema()==(0,255),'Glyph coverage')
    elif p.suffix=='.shader':
        shader=p.read_text()
        for token in ['UNITY_VERTEX_INPUT_INSTANCE_ID','UNITY_VERTEX_OUTPUT_STEREO','UNITY_SETUP_INSTANCE_ID','UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO','UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX','ForwardBase','ShadowCaster','UnityCG.cginc']:
            check(token in shader,'Missing shader token',token)
r=all_records[base/'TerminatorCity.unity']
bytype=collections.defaultdict(list)
for uid,(name,obj) in r.items():
    bytype[name].append((uid,obj))
def oftype(uid,name):
    check(r[uid][0]==name,'Expected',name,uid)
    return r[uid][1]
def get(link,name):
    return oftype(reference(link),name)
def go(o):
    return get(o['m_GameObject'],'GameObject')
def transform(o):
    return get(o['m_Component'][0]['component'],'Transform')
def find_path(t,path):
    if not path:return t
    for part in path.split('/'):
        found=[get(c,'Transform') for c in t['m_Children'] if go(get(c,'Transform'))['m_Name']==part]
        check(len(found)==1,'Nonunique or missing animated child',path, part,len(found))
        t=found[0]
    return t
for uid,g in bytype['GameObject']:
    t=transform(g)
    for link in g['m_Component']:
        c=r[reference(link['component'])][1]
        check(reference(c['m_GameObject'])==uid,'Component owner mismatch',uid)
roots=set()
for uid,t in bytype['Transform']:
    for link in t['m_Children']:
        check(reference(get(link,'Transform')['m_Father'])==uid,'Missing parent link',uid)
    if not reference(t['m_Father']):roots.add(uid)
    else:check(uid in [reference(c) for c in get(t['m_Father'],'Transform')['m_Children']],'Missing child link',uid)
    check(abs(np.linalg.norm(arr(t['m_LocalRotation'],'xyzw'))-1)<1e-5,'Non-unit quaternion',uid)
check(set(reference(c) for c in bytype['SceneRoots'][0][1]['m_Roots'])==roots,'SceneRoots mismatch')
for uid,b in bytype['BoxCollider']:
    check(np.all(arr(b['m_Size'])>0),'Invalid box dimensions',uid)
def compare_motion(frames,source,path):
    timeline=np.array([[float(f['time']),*arr(f['value']),*arr(f['inSlope']),*arr(f['outSlope'])] for f in frames])
    check(all(f['weightedMode']==0 for f in frames),'weighted Hermite curves not supported',path)
    anim=source['anim'];dim='xyz'.index(anim['axis'][-1])
    rot=anim['axis'].startswith('r')
    src=np.array(anim['keys'])
    check(np.allclose(src[:,0],timeline[:,0],atol=2e-5),'Sample times differ',path)
    delta=np.diff(src[:,0]);values=src[:,1]
    # Forward evaluation via cubic Bezier conversion of independently read Unity keyframe data.
    samples=0;maximum=0.
    for i,dt in enumerate(delta):
        count=max(8,int(np.ceil(dt*60)));samples+=count
        u=(np.arange(count)/count)[:,None];v=1-u
        p0=timeline[i,1:4];p3=timeline[i+1,1:4]
        p1=p0+timeline[i,7:10]*dt/3.;p2=p3-timeline[i+1,4:7]*dt/3.
        packed=p0*v**3+3*p1*v*v*u+3*p2*v*u*u+p3*u**3
        if anim['mode']=='linear':displacement=values[i]*v+values[i+1]*u
        else:
            a,b=(0.,0.) if anim['mode']=='ease' else anim['mode'][i:i+2]
            displacement=values[i]+(values[i+1]-values[i])*u*u*(3-2*u)+dt*u*v*(v*a-u*b)
        relative=displacement*np.eye(3)[[dim]]
        if rot:
            src_rot=Rotation.from_quat(source['q'])*Rotation.from_rotvec(relative,degrees=True)
            expected=Rotation.from_quat(src_rot.as_quat()*[-1,-1,1,1])
            measured=Rotation.from_euler('zxy',packed[:,[2,0,1]],degrees=True)
            error=np.rad2deg((expected.inv()*measured).magnitude()).max()
        else:
            expected=(relative+source['p'])*[1,1,-1]
            error=np.linalg.norm(expected-packed,axis=1).max()
        maximum=max(maximum,float(error))
    totals['motion samples']+=samples
    field='maximum error deg' if rot else 'maximum error m'
    totals[field]=max(totals[field],maximum)
    check(maximum<0.0002, 'Playback mismatch',path, maximum)
if args.buffers:
    reference_scene=json.loads((args.buffers/'runtime'/'world.json').read_text())
    channels={}
    def walk_channel(parent,node):
        p=parent+'/'+node['name'] if parent else node['name']
        if node.get('anim'):channels[p]=node
        for k in node['kids']:walk_channel(p,k)
    for root in reference_scene['nodes']:
        for kid in root['kids']:walk_channel('',kid)
for uid,anim in bytype['Animator']:
    target=transform(go(anim))
    check(anim['m_Enabled'] and anim['m_ApplyRootMotion']==0 and anim['m_HasTransformHierarchy'],'Disabled Animator or root motion',uid)
    controller=all_records[ext(anim['m_Controller'])]
    layer=controller[9100000][1]['m_AnimatorLayers'][0]
    machine=controller[reference(layer['m_StateMachine'])][1]
    state_id=reference(machine['m_DefaultState'])
    check(state_id in [reference(d['m_State']) for d in machine['m_ChildStates']],'No default child',uid)
    state=controller[state_id][1]
    p=ext(state['m_Motion'])
    clip=all_records[p][7400000][1]
    cfg=clip['m_AnimationClipSettings']
    check(not clip['m_Legacy'] and cfg['m_LoopTime'] and cfg['m_StopTime']>0 and state['m_Speed']>0,'Non-looping motion',p)
    editor={(c['path'],c['attribute']):c['curve']['m_Curve'] for c in clip['m_EditorCurves']}
    aliases={(c['path'],c['attribute']) for c in clip['m_EulerEditorCurves']}
    actual=[(b['attribute'],b['path'],b['customType'],b['typeID']) for b in clip['m_ClipBindingConstant']['genericBindings']]
    expected=[]
    for key,attribute,custom,tag in [('m_PositionCurves',1,0,'m_LocalPosition'),('m_EulerCurves',4,4,'localEulerAnglesRaw')]:
        for curve in clip[key]:
            path=curve['path']
            t=find_path(target,path)
            check(path,'Root animation path')
            expected.append((attribute,zlib.crc32(path.encode('utf8')),custom,4))
            frames=curve['curve']['m_Curve']
            if args.buffers:compare_motion(frames,channels.pop(path),path)
            times=[float(f['time']) for f in frames]
            check(times[0]==0 and np.all(np.diff(times)>0) and abs(times[-1]-cfg['m_StopTime'])<1e-5,'Bad curve times',p,path)
            values=[arr(f['value']) for f in frames]
            if attribute==1:
                check(np.allclose(values[0],arr(t['m_LocalPosition']),atol=1e-5),'Start position mismatch',path)
                check(np.allclose(values[0],values[-1],atol=1e-5),'Translation seam',path)
            else:
                quat=Rotation.from_quat(arr(t['m_LocalRotation'],'xyzw'))
                first,last=[Rotation.from_euler('zxy',v[[2,0,1]],degrees=True) for v in (values[0],values[-1])]
                check((quat.inv()*first).magnitude()<1e-5,'Start rotation mismatch',path)
                check((first.inv()*last).magnitude()<1e-5,'Rotation seam',path)
            for axis in 'xyz':
                scalars=editor[path,tag+'.'+axis]
                if attribute==4:check((path,'m_LocalEulerAngles.'+axis) in aliases,'Missing Euler alias',path)
                check(len(scalars)==len(frames),'Curve size mismatch',path)
                for a,b in zip(scalars,frames):
                    check(a['time']==b['time'] and all(float(a[prop])==float(b[prop][axis]) for prop in ['value','inSlope','outSlope']),'Key mismatch',path)
            totals['transform tracks']+=1;totals['vector keyframes']+=len(frames)
    check(actual==expected,'Curve binding mismatch',p)
    check(len(editor)==3*len(expected),'Editor curve count mismatch',p)
    totals['scalar tracks']+=len(editor)
    print(p.name,len(expected),'animated child transforms, times, editor curves, CRCs and seam OK')
if args.buffers:
    check(not channels,'Missing source tracks',channels.keys())
    raw=(args.buffers/'runtime'/'world.bin').read_bytes()
    data=json.loads((args.buffers/'runtime'/'world.json').read_text())
    entries=[]
    def recurse(node):
        entries.extend(node['mesh'])
        for child in node['kids']:recurse(child)
    for node in data['nodes']:recurse(node)
    check(len(entries)==len(bytype['MeshFilter']),'Source mesh count mismatch')
mapref={ext(item['m_Mesh']):go(item)['m_Name'] for _,item in bytype['MeshFilter']}
meshes=sorted([p for p in meta if p.suffix=='.asset' and p.parent.name=='Meshes'])
check(set(mapref)==set(meshes),'Orphan meshes')
for i,p in enumerate(meshes):
    src=p.read_text()
    body=src.split('\n',3)[3]
    buffers=re.findall('^ *(?:m_IndexBuffer|_typelessdata): ([0-9a-f]+)$',body,re.M)
    check(len(buffers)==2,'Buffer layout',p)
    m=parse(re.sub('^( *(?:m_IndexBuffer|_typelessdata)): [0-9a-f]+$',r'\1: null',body,flags=re.M))['Mesh']
    v=m['m_VertexData'];n=v['m_VertexCount']
    sub=m['m_SubMeshes'][0]
    channels=[(c['stream'],c['offset'],c['format'],c['dimension']) for c in v['m_Channels']]
    check(channels==[(0,0,0,3),(0,12,0,3),(0,0,0,0),(0,24,2,4),(0,28,0,3)]+[(0,0,0,0)]*9,'Unexpected mesh channels',p)
    indices=np.frombuffer(bytes.fromhex(buffers[0]),dtype=['<u2','<u4'][m['m_IndexFormat']]).reshape(-1,3)
    vertices=np.frombuffer(bytes.fromhex(buffers[1]),dtype=[('p','<f4',3),('n','<f4',3),('rgba','u1',4),('uv','<f4',3)])
    check(0<=indices.min() and indices.max()<n and len(vertices)==n and vertices.nbytes==40*n==v['m_DataSize'],'Invalid mesh data',p)
    check(sub['indexCount']==indices.size and sub['vertexCount']==n and sub['firstByte']==sub['baseVertex']==sub['firstVertex']==sub['topology']==0,'Bad submesh',p)
    coords=vertices['p'];norm=vertices['n']
    check(np.all(np.isfinite(vertices['uv'])) and np.all(np.isfinite(coords)) and np.all(np.isfinite(norm)),'Nonfinite mesh',p)
    totals['zero normals']+=int((np.linalg.norm(norm,axis=1)<.9).sum())
    check(np.all(abs(coords-arr(m['m_LocalAABB']['m_Center']))<=arr(m['m_LocalAABB']['m_Extent'])+.00001) and m['m_LocalAABB']==sub['localAABB'],'AABB mismatch',p)
    a,b,c=coords[indices].transpose(1,0,2)
    crosses=np.cross(b-a,c-a)
    dots=(crosses*norm[indices].sum(1)).sum(1)
    totals['negative winding normal dot']+=int((dots<0).sum())
    totals['degenerate triangles']+=int((np.linalg.norm(crosses,axis=1)<1e-10).sum())
    if (dots>0).mean()<1.:warn(f"{p.name} {(dots<=0).sum()}/{len(dots)} faces with ambiguous or inconsistent normals")
    if args.buffers:
        e=entries[i];o=e['offset']
        srcpos=np.frombuffer(raw,'<f4',count=n*3,offset=o).reshape(n,3)
        srcnorm=np.frombuffer(raw,'i1',count=n*3,offset=o+n*12).reshape(n,3)
        srcrgba=np.frombuffer(raw,'u1',count=n*4,offset=o+n*15).reshape(n,4)
        srcuv=np.frombuffer(raw,'<i4',count=n*2,offset=o+n*19).reshape(n,2)
        source_index=np.frombuffer(raw,'u1',count=n,offset=o+n*27)
        srcix=np.frombuffer(raw,'<u4',count=indices.size,offset=o+n*28).reshape(-1,3)
        check(n==e['vc'] and len(indices)==e['tc'] and mapref[p]==e['mat']['id'],'Source metadata mismatch',p)
        check(np.array_equal(srcpos*[1,1,-1],coords) and np.allclose(srcnorm*[1,1,-1]/127,norm,atol=1e-7),'Space transform mismatch',p)
        check(np.array_equal(srcrgba,vertices['rgba']) and np.array_equal(srcuv/8192,vertices['uv'][:,:2]) and np.array_equal((source_index+.5)/128.,vertices['uv'][:,2]) and np.array_equal(srcix[:,::-1],indices),'Repack mismatch',p)
        totals['matched source meshes']+=1
    totals['triangles']+=len(indices);totals['vertices']+=n
    totals['mesh bytes']+=indices.nbytes+vertices.nbytes
print(json.dumps(dict(scene={k:len(d) for k,d in bytype.items()},counts=dict(totals),warnings=warnings,sceneSHA256=hashlib.sha256((base/'TerminatorCity.unity').read_bytes()).hexdigest()),indent=2))
print("Static analysis only. Shader compilation, Unity loading, VRChat execution and stereo visuals require actual Unity/VRChat.")
