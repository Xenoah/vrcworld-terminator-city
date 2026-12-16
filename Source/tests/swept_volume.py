"""Conservative swept bounds of the actual Unity asset curves vs the standing grid.
For translation, enclose a Hermite span by its Bezier control hull. For rotation, use the
angle interval covered by its Bezier control hull and the extrema of each corner arc. Ancestors may move independently.
"""
from pathlib import Path
import hashlib, math, json, argparse
import numpy as np
import yaml
from scipy.spatial.transform import Rotation
from check_unity import loader,array,documents,validate

def assets(target):
    files={}
    for path in target.rglob('*.meta'):
        guid=yaml.load(path.read_text(),Loader=loader)['guid']
        files[guid]=path.with_suffix('')
    db=documents(target/'TerminatorCity.unity')
    tr=lambda elem:db[elem['fileID']][1]
    def transform(component):
        return tr(tr(component['m_GameObject'])['m_Component'][0]['component'])
    def name(t):
        return tr(t['m_GameObject'])['m_Name']
    def lineage(t):
        yield t
        while t['m_Father']['fileID']:
            t=tr(t['m_Father']);yield t
    curves={};samples={}
    for tag,comp in db.values():
        if tag!='Animator':continue
        control=documents(files[comp['m_Controller']['guid']])
        layer=control[9100000][1]['m_AnimatorLayers'][0]
        machine=control[layer['m_StateMachine']['fileID']][1]
        state=control[machine['m_DefaultState']['fileID']][1]
        clip=documents(files[state['m_Motion']['guid']])[7400000][1]
        for kind in ['m_PositionCurves','m_EulerCurves']:
            for chan in clip[kind]:
                t=transform(comp)
                for part in chan['path'].split('/'):
                    (t,)=[tr(e) for e in t['m_Children'] if name(tr(e))==part]
                assert id(t) not in curves
                keys=chan['curve']['m_Curve'];assert all(not k['weightedMode'] for k in keys)
                points=[array(k['value']) for k in keys]
                for a,b in zip(keys,keys[1:]):
                    gain=(float(b['time'])-float(a['time']))/3
                    points.extend([array(a['value'])+gain*array(a['outSlope']),array(b['value'])-gain*array(b['inSlope'])])
                lo,hi=np.min(points,axis=0),np.max(points,axis=0)
                curves[id(t)]=(kind,lo,hi,clip['m_Name']+'/'+chan['path'])
                # Independently evaluate every 1/60 s and check all the transformed corners.
                ts=np.array([float(k['time']) for k in keys])
                n=int(round(ts[-1]*60))+1
                times=np.linspace(0,ts[-1],n)
                index=np.clip(np.searchsorted(ts,times,side='left')-1,0,len(ts)-2)
                dt=(ts[index+1]-ts[index])[:,None]
                u=(times[:,None]-ts[index,None])/dt
                vec=lambda i,key:np.asarray([array(k[key]) for k in keys])[i]
                f=vec(index,'value')*(1-3*u*u+2*u**3)+vec(index+1,'value')*(3*u*u-2*u**3)
                f+=dt*((1-u)**2*u*vec(index,'outSlope')-(1-u)*u**2*vec(index+1,'inSlope'))
                r=Rotation.from_quat(array(t['m_LocalRotation'],'xyzw')).as_matrix()
                off=array(t['m_LocalPosition'])
                if kind=='m_PositionCurves':samples[id(t)]=(r,f)
                else:samples[id(t)]=(Rotation.from_euler('zxy',f[:,[2,0,1]],degrees=True).as_matrix(),off)

    def apply(c,h,t):
        assert (array(t['m_LocalScale'])==1).all()
        offset=array(t['m_LocalPosition'])
        R=Rotation.from_quat(array(t['m_LocalRotation'],'xyzw')).as_matrix()
        if id(t) in curves:
            kind,lo,hi,path=curves[id(t)]
            if kind=='m_PositionCurves':
                return (lo+hi)*.5+R@c,(hi-lo)*.5+abs(R)@h
            else:
                (axis,)=np.nonzero(hi-lo>1e-9)[0]
                planes=[(axis+1)%3,(axis+2)%3]
                assert np.max(abs(np.r_[hi[planes],lo[planes]]))<1e-10
                t0,t1=map(math.radians,(lo[axis],hi[axis]))
                # a*cos(t)+b*sin(t) is a sinusoid with maxima at phase atan2(b,a).
                def limits(a,b):
                    ends=[a*math.cos(t)+b*math.sin(t) for t in (t0,t1)]
                    phase=math.atan2(b,a)
                    if (phase-t0)%(2*math.pi)<=t1-t0+1e-12:ends.append(math.hypot(a,b))
                    if (phase+math.pi-t0)%(2*math.pi)<=t1-t0+1e-12:ends.append(-math.hypot(a,b))
                    return min(ends),max(ends)
                a,b=planes
                corners=[(c[a]+u*h[a],c[b]+v*h[b]) for u in (-1,1) for v in (-1,1)]
                for component,spans in [(a,[limits(x,-y) for x,y in corners]),(b,[limits(y,x) for x,y in corners])]:
                    low=min(e[0] for e in spans);high=max(e[1] for e in spans)
                    c[component]=(low+high)*.5;h[component]=(high-low)*.5
                return offset+c,h
        return offset+R@c,abs(R)@h
    bounds={};checked=0
    signs=np.array(np.meshgrid([-1,1],[-1,1],[-1,1])).reshape(3,8).T
    for tag,comp in db.values():
        if tag!='MeshFilter':continue
        nodes=list(lineage(transform(comp)))
        affected=[curves[id(n)][-1] for n in nodes if id(n) in curves]
        if not affected:continue
        mesh=files[comp['m_Mesh']['guid']]
        hdr=mesh.read_text().split('  m_Shapes:',1)[0].split('\n',3)[3]
        box=yaml.load(hdr,Loader=loader)['Mesh']['m_SubMeshes'][0]['localAABB']
        c=array(box['m_Center']);h=array(box['m_Extent'])
        cloud=c+signs*h
        for entry in nodes:
            c,h=apply(c,h,entry)
            if id(entry) in samples:
                matrix,origin=samples[id(entry)]
                cloud=cloud@matrix.swapaxes(-1,-2)+origin[...,None,:]
            else:
                matrix=Rotation.from_quat(array(entry['m_LocalRotation'],'xyzw')).as_matrix()
                cloud=cloud@matrix.T+array(entry['m_LocalPosition'])
        checked+=cloud.size//3
        assert np.max(abs(cloud-c)-h)<1e-7,mesh
        bounds.setdefault(affected[0],[]).append((mesh.stem,c,h))
    assert len(curves)==len(bounds)
    return bounds,checked

class Sweep:
    def __init__(self,target):
        self.bounds,self.count=assets(target)
        self.results=[]
    def test(self,x,z,level,allowed,radius,height):
        p=np.column_stack([x[allowed],level[allowed]+height/2,z[allowed]])
        metrics={}
        for path,boxes in self.bounds.items():
            minimum=np.inf
            for name,c,h in boxes:
                delta=abs(p-c)-h
                # Euclidean distance from the vertical cylinder to the swept box.
                flat=np.maximum(delta[:,0],0)**2+np.maximum(delta[:,2],0)**2
                flat=np.maximum(0,np.sqrt(flat)-radius)
                dist2=flat**2+np.maximum(0,delta[:,1]-height*.5)**2
                j=dist2.argmin()
                if dist2[j]<minimum:
                    minimum=dist2[j];sample=p[j].copy();sample[1]-=height/2;closest=name
            metrics[path]=dict(lower_bound_m=math.floor(math.sqrt(minimum)*1e4)/1e4,closest_box=closest,
                sample_unity_x_y_z=sample.round(4).tolist())
        self.results.append(dict(radius_m=radius,height_m=height,grid_samples=len(p),
            min_m=min(o['lower_bound_m'] for o in metrics.values()),channels=metrics))
    def result(self,target):
        meshes=sum(map(len,self.bounds.values()))
        return dict(scene_sha256=hashlib.sha256((target/'TerminatorCity.unity').read_bytes()).hexdigest(),
            description='Native mesh bounds expanded through all translation Bezier hulls and pivot arc extrema. Clearance to upright cylinders on the connected 5 cm grid. Zero is inconclusive. No jump, IK, continuous player movement or runtime resampling test.',
            envelope_corner_checks_60hz=self.count,animated_pivots=len(self.bounds),moving_meshes=meshes,mesh_cylinder_pairs=meshes*sum(i['grid_samples'] for i in self.results),
            cases=self.results)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('target',nargs='?',type=Path,default=Path(__file__).resolve().parents[1]/'staging/Assets/TerminatorCity')
    arg=parser.parse_args()
    sweep=Sweep(arg.target)
    validate(arg.target,sweep=sweep)
    result=sweep.result(arg.target)
    print(json.dumps(result,indent=2))
    assert all(c['min_m']>0 for c in result['cases']),'An envelope overlaps or grazes a cylinder, inspect individually'
