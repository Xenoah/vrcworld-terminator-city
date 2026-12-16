"""Compare supported foot positions against the surface of the exported render geometry.
The centres are produced by the same Unity collider reader that tests 19 destinations.
"""
from pathlib import Path
import json,sys,numpy as np
from scipy.spatial.transform import Rotation
from scipy.ndimage import distance_transform_edt
from collections import Counter
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'src'))
from build import rtcore_scene,mesh_construction
from runtime import read
class Sweep:
    def __init__(self):
        raw=(base/'working/world.bin').read_bytes()
        doc=json.loads((base/'working/world.json').read_text())
        self.scene=rtcore_scene.EmbreeScene();self.buckets=[];tri=[]
        def visit(n,path,x=np.zeros(3),r=np.eye(3)):
            if n['anim']:return
            x=x+r@np.asarray(n['p']);r=r@Rotation.from_quat(n['q']).as_matrix()
            for b in n['mesh']:
                if b['mat']['tex']=='glyph' or b['mat']['id']=='earth':continue
                (v,*_),idx=read(raw,b,False)
                tri.append((v@r.T+x)[idx])
                self.buckets.append((path+n['name']+'/'+b['mat']['id'],len(idx)))
            for child in n['kids']:visit(child,path+n['name']+'/',x,r)
        for n in doc['nodes']:visit(n,'')
        self.ends=np.cumsum([n for _,n in self.buckets])
        self.mesh=mesh_construction.TriangleMesh(self.scene,np.asarray(np.concatenate(tri),dtype='f'))
        self.checks={}
    def test(self,x,z,level,allowed,radius,height):
        pts=np.column_stack([x[allowed],level[allowed],-z[allowed]]).astype('f')
        interior=distance_transform_edt(allowed)[allowed]>.3/.05
        def report(o,d,miss,threshold):
            hit=self.scene.run(np.ascontiguousarray(o,'f'),np.broadcast_to(np.array(d,'f'),o.shape).copy(),output=1)
            dist=hit['tfar'];bad=miss(dist)
            ids=np.searchsorted(self.ends,hit['primID'][bad],side='right')
            names=np.array([self.buckets[i][0] if j!=-1 else 'void' for i,j in zip(ids,hit['primID'][bad])])
            q=np.flatnonzero(bad)
            examples=[]
            for name in sorted(set(names),key=lambda n:-np.count_nonzero(names==n))[:10]:
                ix=q[names==name]
                k=ix[0]
                examples.append(dict(batch=str(name),count=len(ix),sample_xyz=pts[k].astype(float).round(3).tolist(),distance=round(float(dist[k]),6)))
            return dict(threshold=threshold,violations=len(q),central_violations=int(interior[q].sum()),examples=examples)
        self.checks[str(radius)]=dict(height=height,grid_points=len(pts),central_grid_points=int(interior.sum()),
            overhead=report(pts+[0,.075,0],[0,1,0],lambda d:d<height-.075,'stationary surface within body height, starting 7.5 cm above floor'),
            floor_contact=report(pts+[0,.075,0],[0,-1,0],lambda d:abs(d-.075)>.075,'render geometry farther than 7.5 cm below collider'))
    def save(self):
        return dict(spacing_m=.05,reference='Unity collider walkability, exported Blender static mesh including glass. Labels excluded. Centre rays, Y-up, Z south. Central samples are over 30 cm inside the usable grid.',checks=self.checks)
if __name__=='__main__':
    from check_unity import validate
    sweep=Sweep()
    validate(base/'staging/Assets/TerminatorCity',sweep=sweep)
    print(json.dumps(sweep.save(),indent=2))
