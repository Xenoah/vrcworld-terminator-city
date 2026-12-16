"""Conservative test of continuous translated vertical capsules against Unity geometry.
The centreline is the guide's piecewise-linear interpolation through 11,819 samples.
Test all static triangles, including glass and decals, plus 43 full-cycle moving bounds.
Raise only the bottom by 25 mm to allow contact with floor trim. No player physics.
"""
import sys,math,hashlib,re,json,argparse
from pathlib import Path
import numpy as np
import yaml
from scipy.ndimage import map_coordinates
from scipy.spatial.transform import Rotation
from check_unity import validate,documents,loader,array
from swept_volume import assets
LIFT=.025
EPS=.0001
class Walk:
    def __init__(self,route):
        self.route=route
        self.poses=[]
        self.shapes=[]
    def test(self,x,z,level,allowed,radius,height):
        points=[]
        for a,b in zip(self.route,self.route[1:]):
            n=math.ceil(math.dist(a,b)/.025)
            points.extend(np.linspace(a,b,n,endpoint=False))
        points.append(self.route[-1])
        xz=np.array(points);xz[:,1]*=-1.
        rows=(xz[:,1]-z[0,0])*20;cols=(xz[:,0]-x[0,0])*20
        assert allowed[np.rint(rows).astype(int),np.rint(cols).astype(int)].all()
        y=map_coordinates(level,[rows,cols],order=1)
        q=np.c_[xz[:,0],y,xz[:,1]]
        assert len(q)==11819 and np.isfinite(q).all()
        self.poses.append(q)
        self.shapes.append((radius,height))
def stationary(root,moving):
    refs={yaml.load(p.read_text(),Loader=loader)['guid']:p.with_suffix('') for p in (root/'Meshes').glob('*.meta')}
    scene=documents(root/'TerminatorCity.unity')
    def get(q):return scene[q['fileID']][1]
    def world(tr):
        pos=array(tr['m_LocalPosition'])
        rot=Rotation.from_quat(array(tr['m_LocalRotation'],'xyzw')).as_matrix()@np.diag(array(tr['m_LocalScale']))
        if tr['m_Father']['fileID']:
            rp,rq=world(get(tr['m_Father']))
            return rp+rq@pos,rq@rot
        return pos,rot
    tri=[];labels=[];seen=set()
    for kind,obj in scene.values():
        if kind!='MeshFilter':continue
        mesh=refs[obj['m_Mesh']['guid']]
        assert mesh.stem not in seen
        seen.add(mesh.stem)
        if mesh.stem in moving:continue
        anchor=get(get(obj['m_GameObject'])['m_Component'][0]['component'])
        p,m=world(anchor)
        data=mesh.read_text()
        raw=bytes.fromhex(re.search('_typelessdata: ([0-9a-f]+)',data)[1])
        v=np.frombuffer(raw,'<f4').reshape(-1,10)[:,:3]@m.T+p
        idx=bytes.fromhex(re.search('m_IndexBuffer: ([0-9a-f]+)',data)[1])
        f=np.frombuffer(idx,'<u4' if 'm_IndexFormat: 1' in data else '<u2').reshape(-1,3)
        tri.append(v[f])
        labels.append((mesh.stem,len(f)))
    assert moving<=seen and len(seen)==137 and len(labels)==94
    return np.concatenate(tri),labels
def survivors(q,r,h,tri):
    # Each triangular face is projected onto its own unit normal. The swept
    # capsule is the convex hull of the four core endpoints plus a radius-r ball.
    # A strict gap on this axis suffices, including between samples.
    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    n=n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1.e-15)
    faces=np.einsum('ijk,ik->ij',tri,n)
    core=np.concatenate([q+[0,LIFT+r,0],q+[0,h-r,0]],axis=0)
    # Bound every core endpoint using its axis-aligned box. Projection onto each
    # normal costs constant space per candidate, even on a long route.
    lo,hi=core.min(0),core.max(0)
    mid=n@((lo+hi)*.5);delta=abs(n)@((hi-lo)*.5)
    sep=(mid-delta-faces.max(1)>r+EPS)|(faces.min(1)-mid-delta>r+EPS)
    return ~sep
def solve(q,r,h,tri,bounds):
    allmin=tri.min(1);allmax=tri.max(1)
    boxlow=np.array([c-e for _,c,e in bounds]);boxhigh=np.array([c+e for _,c,e in bounds])
    counts=dict(whole_steps=len(q)-1,axis_box_excluded=0,core_box_distance_excluded=0,face_normal_excluded=0,ambiguous=0,moving_aabb_overlaps=0)
    incident=[];close=[]
    def broad(start,end,candidates):
        qsub=q[start:end+1]
        low=qsub.min(0)+[-r,LIFT,-r]-EPS;high=qsub.max(0)+[r,h,r]+EPS
        if candidates is None:
            ok=np.flatnonzero(((allmin<=high)&(allmax>=low)).all(1))
        else:
            ok=candidates[((allmin[candidates]<=high)&(allmax[candidates]>=low)).all(1)]
        if not len(ok):return
        lo=low+r+EPS;hi=high-r-EPS
        # Euclidean distance between the box of capsule axes and triangle box.
        # Any point of a capsule lies within radius r of that core box.
        gap=np.maximum(np.maximum(lo-allmax[ok],allmin[ok]-hi),0.)
        distances=np.linalg.norm(gap,axis=1)
        valid=distances<=r+EPS
        counts['core_box_distance_excluded']+=int((~valid).sum())*(end-start)
        ok=ok[valid]
        if not len(ok):return
        keep=survivors(qsub,r,h,tri[ok])
        counts['face_normal_excluded']+=int((~keep).sum())*(end-start)
        ok=ok[keep]
        if not len(ok):return
        if end-start==1:
            counts['ambiguous']+=len(ok)
            if len(incident)<10:incident.append((start,ok[:4].tolist()))
            return
        mid=(start+end)//2
        broad(start,mid,ok);broad(mid,end,ok)
    broad(0,len(q)-1,None)
    counts['axis_box_excluded']=int(len(tri))*(len(q)-1)-counts['ambiguous']-counts['face_normal_excluded']-counts['core_box_distance_excluded']
    lows=np.minimum(q[1:],q[:-1])+[-r,LIFT,-r]
    highs=np.maximum(q[1:],q[:-1])+[r,h,r]
    axisgap=np.maximum(lows[:,None,:]-boxhigh[None,:,:],boxlow[None,:,:]-highs[:,None,:])
    gaps=np.linalg.norm(np.maximum(axisgap,0),axis=2)
    counts['moving_aabb_overlaps']=int((gaps<=EPS).sum())
    counts['moving_minimum_gap_m']=float(np.floor(gaps.min()*1.e5)/1.e5)
    return counts,incident
def controls():
    # Cross a thin surface at a point between sample endpoints, under the
    # shoulder, near the floor and at the top of the head. For exactly touching
    # faces the conservative solver must not certify separation.
    q=np.array([[-1.,0,0],[1.,0,0]])
    r,h=.29,1.85
    vec=np.array([.1,.1,.1])
    far=[('far',np.array([10.,10.,10.]),vec)]
    near=[('near',np.array([0.,1.,0.]),vec)]
    cases={}
    for name,t,hit in [
        ('between',[[0.,.6,-.5],[0.,.6,.5],[0.,1.8,0.]],True),
        ('head',[[0.,h,0],[0.,h+.1,.1],[.1,h+.1,-.1]],True),
        ('low',[[0.,LIFT,0],[.2,LIFT-.02,.3],[.4,LIFT-.02,-.3]],True),
        ('lateral',[[0.,.5,r],[.2,1.,r+.1],[-.2,1.,r+.1]],True),
        ('over',[[0.,h+.001,0],[.2,h+.001,.3],[.4,h+.001,-.3]],False),
        ('under',[[0.,LIFT-.001,0],[.2,0,.3],[.4,0,-.3]],False),
        ('side',[[0.,1.,r+.001],[.2,1.,r+.1],[-.2,1.,r+.1]],False)]:
        out,_=solve(q,r,h,np.array([t]),far)
        assert (out['ambiguous']==1)==hit and out['moving_aabb_overlaps']==0
        cases[name]='flagged' if hit else 'separated'
    out,_=solve(q,r,h,np.array([t]),near)
    assert out['moving_aabb_overlaps']==1
    cases['moving_box']='flagged'
    return cases
def check(root,route_path):
    source=json.loads(route_path.read_text())
    assert hashlib.sha256((root/'TerminatorCity.unity').read_bytes()).hexdigest()==source['geometry_sha256']
    sample=Walk(source['route']);validate(root,sweep=sample)
    assert len(sample.shapes)==3 and all(np.array_equal(sample.poses[0],x) for x in sample.poses)
    motion,checks=assets(root)
    bounds=[box for group in motion.values() for box in group]
    assert len(bounds)==43
    tri,labels=stationary(root,{name for name,c,h in bounds})
    assert np.isfinite(tri).all()
    ends=np.cumsum([n for name,n in labels]);reports=[]
    for q,(r,h) in zip(sample.poses,sample.shapes):
        out,incident=solve(q,r,h,tri,bounds)
        for start,ix in incident:
            print('Inspect',r,q[start].round(3),[(labels[np.searchsorted(ends,i,side='right')][0],i) for i in ix],file=sys.stderr)
        print(r,h,out,file=sys.stderr,flush=True)
        assert out['axis_box_excluded']>0
        assert sum(n for k,n in out.items() if k.endswith('_excluded'))==len(tri)*(len(q)-1)
        assert not incident and out['moving_aabb_overlaps']==0
        reports.append(dict(radius_m=r,head_m=h,**out))
    return dict(scene=source['geometry_sha256'],guide_evidence=hashlib.sha256(route_path.read_bytes()).hexdigest(),
        sample_centers_per_pose=len(sample.poses[0]),floor_contact_allowance_m=LIFT,separation_epsilon_m=EPS,
        controls=controls(),static_meshes=len(labels),static_triangles=len(tri),moving_envelopes=len(bounds),body_tests=reports,
        method='A vertical capsule along each segment between successive interpolated grid heights. Core extends from 25 mm plus radius to height minus radius. Conservative world-axis bounds, core-box Euclidean distance, then projections on each triangle normal. Moving meshes use full-cycle swept boxes. Strict separation requires over 0.1 mm gap on an axis. No PhysX, jumping, arbitrary avatar extensions, runtime curve resampling or areas away from the route.')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('assets',type=Path)
    p.add_argument('guide_evidence',type=Path)
    opt=p.parse_args();print(json.dumps(check(opt.assets,opt.guide_evidence),indent=2))
