"""Optimize only draw data. World canonical geometry, animation and materials remain intact.
Group compatible surfaces by map and opacity, splitting large regions for frustum culling.
One exact half-texel palette index per vertex avoids introducing extra draw calls for tints.
"""
from pathlib import Path
import numpy as np
from PIL import Image
import json,hashlib,itertools,collections,copy
ROOT=Path(__file__).resolve().parents[1]
W=ROOT/'working'; OUT=W/'runtime'
PALETTE=128
def nodes(seq):
    for n in seq:
        yield n
        yield from nodes(n['kids'])
def textures(look):
    table=np.zeros((2,PALETTE,3),dtype=np.uint8)
    assert len(look)<=PALETTE
    for i,m in enumerate(look.values()):
        table[0,i]=list(bytes.fromhex(m['color'].strip('#')))
        phys=np.array([m['metal'],m['rough'],m['emission']])*[100,100,50]
        assert (phys>=0).all() and (phys<=255).all()
        table[1,i]=np.rint(phys).astype('u1')
        assert np.max(abs(table[1,i].astype(float)-phys))<=.5
    Image.fromarray(table).save(W/'maps'/'palette.png')
    return table
def material(m):
    g='glass' if m['opacity']<1. else m['tex'] or 'flat'
    return dict(id=g,tex=m['tex'],opacity=m['opacity'],color='#ffffff',metal=1.,rough=1.,emission=1.)
def read(raw,b,runtime):
    a=b['offset'];v=b['vc'];f=b['tc']
    def get(d,c,n=v):
        nonlocal a
        q=np.frombuffer(raw,d,count=n*c,offset=a).reshape(n,c);a+=q.nbytes;return q
    fields=[get('<f',3),get('i1',3),get('u1',4),get('<i',2)]
    if runtime:fields.append(get('u1',1))
    return fields,get('<u4',3,f)
def split(pos,faces,maxtri):
    if len(faces)<=maxtri:
        yield faces
        return
    centres=np.mean(pos[faces],axis=1)
    axis=np.argmax(np.percentile(centres,95,axis=0)-np.percentile(centres,5,axis=0))
    ids=np.argsort(centres[:,axis],kind='stable')
    for section in np.array_split(ids,2):
        yield from split(pos,faces[np.sort(section)],maxtri)
def optimize():
    OUT.mkdir(exist_ok=True)
    source=json.loads((W/'world.json').read_text())
    raw=(W/'world.bin').read_bytes()
    look={}
    for n in nodes(source['nodes']):
        for b in n['mesh']:
            m=b['mat'];assert look.setdefault(m['id'],m)==m
    palette=textures(look)
    ids={k:i for i,k in enumerate(look.keys())}
    def count(data):
        es=[b for n in nodes(data['nodes']) for b in n['mesh']]
        return dict(meshes=len(es),vertices=sum(b['vc'] for b in es),triangles=sum(b['tc'] for b in es),
          materials=len(set(b['mat']['id'] for b in es)))
    data=copy.deepcopy(source)
    with (OUT/'world.bin').open('wb') as file:
        for n in nodes(data['nodes']):
            bins=collections.defaultdict(list);meshes=n['mesh'];n['mesh']=[]
            for m in meshes:bins[material(m['mat'])['id']].append(m)
            for group,batch in bins.items():
                start=0;ts=[];allfields=[]
                for b in batch:
                    fields,tri=read(raw,b,False)
                    fields.append(np.full((b['vc'],1),ids[b['mat']['id']],dtype=np.uint8))
                    allfields.append(fields)
                    ts.append(tri+start);start+=b['vc']
                ts=np.concatenate(ts)
                fields=[np.concatenate(parts) for parts in zip(*allfields)]
                limit={'terrain':12200,'colony':20500,'quarters':19500,'viaduct':15300,'station':26500}.get(n['name'],47000)
                for chunk in split(fields[0],ts,limit):
                    indices,order=np.unique(chunk,return_inverse=True)
                    record=dict(vc=len(indices),tc=len(chunk),mat=material(batch[0]['mat']),offset=file.tell())
                    for f in fields:file.write(f[indices].tobytes())
                    file.write(order.reshape(-1,3).astype('<u4').tobytes())
                    n['mesh'].append(record)
    data['palette_width']=PALETTE
    (OUT/'world.json').write_text(json.dumps(data,separators=(',',':')))
    (OUT/'palette.json').write_text(json.dumps(list(look.values()),indent=2))
    out=(OUT/'world.bin').read_bytes()
    # Prove that every original triangle and attribute tuple occurs exactly once in
    # its source rig, with the same vertex order. Material indices travel per vertex.
    def corners(buf,n,runtime):
        slots=[]
        for b in n['mesh']:
            f,t=read(buf,b,runtime)
            if not runtime:f.append(np.full((b['vc'],1),ids[b['mat']['id']],dtype=np.uint8))
            assert np.all(np.ptp(f[4].ravel()[t],axis=1)==0)
            seq=np.concatenate([np.ascontiguousarray(field).view('u1').reshape(b['vc'],-1) for field in f],axis=1)
            slots.append(seq[t].reshape(-1,84).view('V84').ravel())
        return np.sort(np.concatenate(slots))
    sha=hashlib.sha256()
    for n,r in zip(nodes(source['nodes']),nodes(data['nodes']),strict=True):
        assert n['name']==r['name']
        orig=corners(raw,n,False);changed=corners(out,r,True)
        assert np.array_equal(orig,changed)
        sha.update(changed.tobytes())
    info=dict(canonical=count(source),runtime=count(data),same_oriented_triangle_corners=True,
              corner_sha256=sha.hexdigest(),runtime_bytes=len(out),palette_width=PALETTE)
    print(json.dumps(info,indent=2))
    (W/'runtime-check.json').write_text(json.dumps(info,indent=2))
if __name__=='__main__':optimize()
