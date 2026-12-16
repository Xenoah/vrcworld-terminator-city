"""Ray test the actual 24 fps WebGL tour camera, including transforming moving parts."""
import numpy as np
from pathlib import Path
import sys,os,json,hashlib
from scipy.spatial.transform import Rotation
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'src'))
from build import rtcore_scene,mesh_construction
from runtime import read
from fabricate import unit
source=base/'src'/'traverse.json'
cuts=json.loads(source.read_text());fps=24
def camera():
    for i,cut in enumerate(cuts[:-1]):
        a,label,x,y,f0,u,v,f1=cut;b=cuts[i+1][0]
        for j in range(a*fps,b*fps):
            t=j/fps;k=(t-a)/(b-a);w=k if i==1 else k*.61+.39*k*k*(3.-2.*k)
            mix=lambda a,b:(1.-w)*np.asarray(a)+w*np.asarray(b)
            p=mix(x,u);d=unit(mix(y,v)-p)
            sx=unit(np.cross(d,[0.,1.,0.]))
            sy=np.cross(sx,d)
            z,l=np.mgrid[-1:1:5j,-1:1:9j]
            beam=d+(sx*l.reshape(-1,1)*16/9+sy*z.reshape(-1,1))*np.tan(np.deg2rad(mix(f0,f1)*.5))
            yield i,t,p,beam
def channel(anim,ts):
    keys=np.asarray(anim['keys']);t=np.mod(ts,keys[-1,0])
    i=np.searchsorted(keys[:,0],t,side='right').clip(1,len(keys)-1)-1
    a,x=keys[i].T;b,y=keys[i+1].T
    d=b-a;f=(t-a)/d
    if anim['mode']=='linear':return x+(y-x)*f
    speeds=np.zeros(len(keys)) if anim['mode']=='ease' else np.asarray(anim['mode'])
    return x+(y-x)*f*f*(3-2*f)+d*f*(1-f)*((1-f)*speeds[i]-f*speeds[i+1])
def scan():
    data=json.loads((base/'working'/'world.json').read_text())
    raw=(base/'working'/'world.bin').read_bytes()
    stamps,ts,eyes,beams=map(np.asarray,zip(*camera()))
    depth=np.full(beams.shape[:2],np.inf);total=0
    def visit(group,r,x):
        nonlocal total
        orient=np.broadcast_to(Rotation.from_quat(group['q']).as_matrix(),(len(ts),3,3)).copy()
        offset=np.broadcast_to(group['p'],(len(ts),3)).copy()
        a=group['anim']
        if a:
            axis=a['axis'][-1];v=channel(a,ts)
            if a['axis'].startswith('r'):orient=orient@Rotation.from_euler(axis,v[:,None],degrees=True).as_matrix()
            else:offset[:,'xyz'.index(axis)]+=v
        x=x+np.einsum('ijk,ik->ij',r,offset)
        r=r@orient
        triangles=[]
        for mesh in group['mesh']:
            (p,*_),idx=read(raw,mesh,False)
            triangles.append(p[idx])
        if triangles:
            scene=rtcore_scene.EmbreeScene()
            geo=mesh_construction.TriangleMesh(scene,np.ascontiguousarray(np.concatenate(triangles),'f'))
            o=np.einsum('ij,ijk->ik',eyes-x,r)
            origins=np.repeat(o,beams.shape[1],axis=0).astype('f')
            dirs=np.einsum('inj,ijk->ink',beams,r).reshape(-1,3)
            hits=scene.run(origins,np.ascontiguousarray(unit(dirs),'f'),query='DISTANCE')/np.linalg.norm(dirs,axis=1)
            total+=len(hits)
            np.minimum(depth,hits.reshape(depth.shape),out=depth)
        for n in group['kids']:visit(n,r,x)
    for n in data['nodes']:visit(n,np.eye(3)[None,:,:],np.zeros((1,3)))
    near=.05
    shots=[]
    for i,(a,title,*etc) in enumerate(cuts[:-1]):
        values=depth[stamps==i]
        close=values.min(axis=1)
        shots.append(dict(name=title,frames=len(close),minimum_forward_depth_m=round(float(close.min()),5),time=float(ts[stamps==i][np.argmin(close)]),
            clipped_rays=int(np.count_nonzero(values<near))))
    print(json.dumps(dict(camera_script=hashlib.sha256(source.read_bytes()).hexdigest(),fps=fps,frames=len(ts),near_m=near,aspect='16:9',rays_per_frame=beams.shape[1],
        individual_assembly_rays=total,shots=shots),ensure_ascii=False,indent=2))
    assert np.isfinite(depth).all() and depth.min()>=near
if __name__=='__main__':scan()
