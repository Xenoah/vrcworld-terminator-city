"""Read back actual native scene. Run on a staging tree or on an extracted delivery."""
from pathlib import Path
import argparse,re,json,sys,zlib
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.ndimage import label
import yaml
from verify_sdk import check_scene
HOME=Path(__file__).resolve().parents[1]
loader=getattr(yaml,'CSafeLoader',yaml.SafeLoader)
def documents(path):
    src=path.read_text(encoding='utf-8-sig')
    pieces=re.split(r'(?m)^--- !u!(\d+) &(-?\d+)\s*$',src)
    records={}
    for cls,i,body in zip(pieces[1::3],pieces[2::3],pieces[3::3]):
        name,fields=next(iter(yaml.load(body,Loader=loader).items()))
        id_=int(i);assert id_ not in records;records[id_]=(name,fields)
    assert records,path;return records
def array(obj,keys='xyz'):return np.array([float(obj[k]) for k in keys])
def props(r):return [d for _,d in r.values()]
def validate(target,work=None,sweep=None):
    scene=target/'TerminatorCity.unity'
    records=documents(scene)
    text=scene.read_text()
    _,_,_,descriptor=check_scene(text)
    files={};counts={}
    for meta in target.rglob('*.meta'):
        item=yaml.load(meta.read_text(),Loader=loader)
        assert str(item['guid']) not in files
        f=Path(str(meta)[:-5]);assert f.exists()
        files[str(item['guid'])]=f
    for f in target.rglob('*'):
        if f.suffix=='.meta':continue
        assert Path(str(f)+'.meta').exists(),f
        if f.suffix not in ('.unity','.controller','.mat','.anim'):continue
        for fid,guid,typ in re.findall(r'\{fileID: (-?\d+), guid: ([a-f0-9]+), type: (\d+)\}',f.read_text()):
            if guid in ('661092b4961be7145bfbe56e1e62337b','4ecd63eff847044b68db9453ce219299'):continue
            assert guid in files,(f,guid)
            assert files[guid].suffix=={'4300000':'.asset','2100000':'.mat','4800000':'.shader','2800000':'.png','9100000':'.controller','7400000':'.anim'}[fid]
    def get(r,cls):
        i=r['fileID'];assert i in records and records[i][0]==cls,(cls,r)
        return records[i][1]
    def local(c):return get(c['m_GameObject'],'GameObject')
    def tr(o):return get(o['m_Component'][0]['component'],'Transform')
    def oftype(name):return [p for key,p in records.values() if key==name]
    for i,(name,item) in records.items():
        counts[name]=counts.get(name,0)+1
        if name=='GameObject':
            for c in item['m_Component']:assert local(records[c['component']['fileID']][1]) is item
        elif name=='Transform':
            assert tr(local(item)) is item
            assert abs(np.linalg.norm(array(item['m_LocalRotation'],'xyzw'))-1)<1e-5
            for ref in item['m_Children']:assert get(ref,'Transform')['m_Father']['fileID']==i
            if item['m_Father']['fileID']!=0: assert {'fileID':i} in get(item['m_Father'],'Transform')['m_Children']
    roots=oftype('SceneRoots')[0]['m_Roots']
    assert len(roots)==sum(not t['m_Father']['fileID'] for t in oftype('Transform'))
    for r in roots:assert get(r,'Transform')['m_Father']['fileID']==0
    assert oftype('RenderSettings')[0]['m_Fog']==0
    assert oftype('Camera')[0]['far clip plane']>1700
    assert len(oftype('MonoBehaviour'))==2
    joint_count=0;loops={}
    for a in oftype('Animator'):
        t=tr(local(a))
        controller=documents(files[a['m_Controller']['guid']])
        layer=controller[9100000][1]['m_AnimatorLayers'][0]
        machine=controller[layer['m_StateMachine']['fileID']][1]
        state=controller[machine['m_DefaultState']['fileID']][1]
        clip=documents(files[state['m_Motion']['guid']])[7400000][1]
        assert clip['m_AnimationClipSettings']['m_LoopTime']==1
        duration=clip['m_AnimationClipSettings']['m_StopTime']
        curves=clip['m_PositionCurves']+clip['m_EulerCurves']
        binds=clip['m_ClipBindingConstant']['genericBindings']
        assert len(binds)==len(curves)
        for curve,binding in zip(curves,binds):
            p=curve['path'];assert binding['path']==zlib.crc32(p.encode()),p
            rot=binding['attribute']==4
            assert binding['customType']==(4 if rot else 0)
            current=t
            for part in p.split('/'):
                children=[get(i,'Transform') for i in current['m_Children']]
                matches=[q for q in children if local(q)['m_Name']==part]
                assert len(matches)==1,(part,p)
                current=matches[0]
            keys=curve['curve']['m_Curve']
            assert keys[0]['time']==0 and abs(keys[-1]['time']-duration)<1e-5
            values=np.array([array(k['value']) for k in keys])
            assert np.isfinite(values).all() and np.ptp(values,axis=0).max()>.001
            if rot:
                R=Rotation.from_quat(array(current['m_LocalRotation'],'xyzw'))
                for value in values[[0,-1]]:
                    pose=Rotation.from_rotvec(value,degrees=True)
                    assert (pose*R.inv()).magnitude()<1e-5
            else:assert np.max(abs(values[[0,-1]]-array(current['m_LocalPosition'])))<1e-5
        loops[clip['m_Name']]=len(curves);joint_count+=len(curves)
    raw=None;objects=[]
    if work:
        raw=(work/'runtime'/'world.bin').read_bytes()
        def collect(g):
            objects.extend(g['mesh'])
            for k in g['kids']:collect(k)
        for group in json.loads((work/'runtime'/'world.json').read_text())['nodes']:collect(group)
        assert len(objects)==counts['MeshFilter']
    nverts=ntris=invalid=0
    for mf in oftype('MeshFilter'):
        path=files[mf['m_Mesh']['guid']]
        txt=path.read_text()
        v=int(re.search('m_VertexCount: (\\d+)',txt)[1])
        data=bytes.fromhex(re.search('_typelessdata: ([0-9a-f]+)',txt)[1])
        assert len(data)==40*v
        b=np.frombuffer(data,dtype=[('p','<f4',3),('n','<f4',3),('c','u1',4),('uv','<f4',3)])
        idx=bytes.fromhex(re.search('m_IndexBuffer: ([0-9a-f]+)',txt)[1])
        t=np.frombuffer(idx,dtype='<u4' if 'm_IndexFormat: 1' in txt else '<u2').reshape(-1,3)
        assert np.isfinite(b['p']).all() and np.isfinite(b['uv']).all()
        assert t.max()<v
        ids=np.unique(t);assert np.max(abs(np.linalg.norm(b['n'][ids],axis=1)-1))<.015,(path,np.min(np.linalg.norm(b['n'][ids],axis=1)))
        assert len(t)*3==int(re.search('indexCount: (\\d+)',txt)[1])
        if raw:
            ix=int(path.name.split('_')[1])-1;obj=objects[ix]
            assert (obj['vc'],obj['tc'])==(v,len(t))
            offset=obj['offset']
            assert np.all(b['p']*[1,1,-1]==np.frombuffer(raw,'<f',3*v,offset).reshape(-1,3))
            assert np.all(t[:,::-1]==np.frombuffer(raw,'<u4',3*len(t),offset+v*28).reshape(-1,3))
        nverts+=v;ntris+=len(t)
    # Foot disk against the actual BoxCollider transforms. Unity +Z is forward.
    step=.05;z,x=np.mgrid[-58:32:step,-24:42:step]
    z=z.round(5);x=x.round(5)
    boxes=[]
    for s in oftype('BoxCollider'):
        assert s['m_Enabled'] and not s['m_IsTrigger']
        p=tr(local(s));origin=array(p['m_LocalPosition']);q=Rotation.from_quat(array(p['m_LocalRotation'],'xyzw'))
        while p['m_Father']['fileID']:
            p=get(p['m_Father'],'Transform');r=Rotation.from_quat(array(p['m_LocalRotation'],'xyzw'))
            origin=r.apply(origin)+array(p['m_LocalPosition']);q=r*q
        is_floor=bool(re.search(r'floor|Habitat deck',local(s)['m_Name'],re.I))
        if not is_floor:assert abs(q.as_matrix()[1,1]-1)<1e-6,'Expected upright guard'
        boxes.append((origin,q.as_matrix(),array(s['m_Size'])*.5,is_floor))
    outcome={}
    targets=[(0,2.69),(16,0),(-16,0),(0,-8),(0,-16),(-2.1,-16),(2.1,-16),(0,-24),(0,-32),(12,-35),(-12,-35),(34.6,0),(34.6,-32),(34.6,24),(-17.5,-32),(-17.5,-45),(-17.5,-52),(0,-52),(8.8,-52)]
    spawn=array(get(descriptor['spawns'][0],'Transform')['m_LocalPosition'])
    for radius,height in [(.29,1.85),(.35,2.15),(.45,2.35)]:
        level=np.full(x.shape,np.nan);blocked=np.zeros(x.shape,bool)
        for center,R,h,isfloor in sorted(boxes,key=lambda entry:not entry[-1]):
            if center[1]-h[1]>=height:continue
            left=np.searchsorted(x[0],center[0]-h[0]-h[2]-1);right=np.searchsorted(x[0],center[0]+h[0]+h[2]+1)
            low=np.searchsorted(z[:,0],center[2]-h[0]-h[2]-1);high=np.searchsorted(z[:,0],center[2]+h[0]+h[2]+1)
            sl=np.s_[low:high,left:right]
            X=x[sl]-center[0];Z=z[sl]-center[2]
            if isfloor:
                N=R[:,1]
                rise=(h[1]-N[0]*X-N[2]*Z)/N[1]
                A=R[0,0]*X+R[1,0]*rise+R[2,0]*Z
                B=R[0,2]*X+R[1,2]*rise+R[2,2]*Z
                area=(abs(A)<=h[0]+.002)&(abs(B)<=h[2]+.002)
                level[sl][area]=center[1]+rise[area]
                continue
            a=np.maximum(0,abs(X*R[0,0]+Z*R[2,0])-h[0]);b=np.maximum(0,abs(X*R[0,2]+Z*R[2,2])-h[2])
            blocked[sl]|=(a*a+b*b<radius*radius)&(center[1]+h[1]>level[sl]+.035)&(center[1]-h[1]<level[sl]+height)
        allowed=np.isfinite(level)&~blocked
        for axis in (0,1):
            adjacent=allowed&np.roll(allowed,1,axis=axis)
            assert np.max(abs(level-np.roll(level,1,axis=axis))[adjacent])<.011
        labels,num=label(allowed)
        at=lambda px,pz:labels[round((pz+58)/step),round((px+24)/step)]
        first=at(spawn[0],spawn[2]);assert first>0
        assert all(at(*p)==first for p in targets),[(p,at(*p)) for p in targets]
        assert all(at(*p)==0 for p in [(0,4.8),(17.92,3),(0,-36.75),(-1.49,-5),(3,-9),(6.21,-16),(12,-39)])
        if sweep is not None:sweep.test(x,z,level,labels==first,radius,height)
        outcome[str(radius)]=dict(height=height,area_m2=round(float((labels==first).sum()*step**2),2),components=num,targets=len(targets),blocked_samples=7)
    return dict(scene=scene.name,components=counts,vertices=nverts,triangles=ntris,animations=loops,joints=joint_count,grid_m=step,walk=outcome,unity_editor='not run')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('target',nargs='?',type=Path,default=HOME/'staging/Assets/TerminatorCity')
    p.add_argument('--compare',action='store_true')
    args=p.parse_args()
    print(json.dumps(validate(args.target,HOME/'working' if args.compare else None),indent=2))
