"""Cosine-weighted single diffuse bounce, baked into the existing RGB vertex channel.
Reads the exported static geometry. Moving pivots keep their own broad illumination.
The first pass is deliberately separate so the source can be compared to bounced light.
"""
import argparse,json,hashlib,sys,time,os
import numpy as np
from pathlib import Path
from optics import Scene,read,W,unit
def directions(samples):
    # Vogel disk, near-uniform projected solid angle with a small polar offset.
    k=np.arange(samples,dtype='f')+.5;rsq=k/samples;ang=k*2.3999632
    return np.column_stack([np.sqrt(rsq)*np.cos(ang),np.sqrt(rsq)*np.sin(ang),np.sqrt(1.-rsq)]).astype('f')
def orthogonal(n):
    # Duff et al.'s orthonormal basis, columns T, B, N
    x,y,z=n.T
    s=np.copysign(1.,z);a=-1./(s+z);b=x*y*a
    return np.stack([np.column_stack([1.+s*x*x*a,s*b,-s*x]),np.column_stack([b,s+y*y*a,-y]),n],axis=2)
def gather(scene,p,n,lobe,width=86000):
    count=len(p);samples=len(lobe)
    ret=np.empty((count,3),'f');size=max(1,width//samples)
    for i in range(0,count,size):
        normal=n[i:i+size]
        dirs=np.ascontiguousarray((orthogonal(normal)@lobe.T).transpose(0,2,1).reshape(-1,3),dtype='f')
        origin=np.repeat(p[i:i+size]+normal*.009,samples,axis=0)
        rgb=scene.trace(origin,dirs,False).reshape(len(normal),samples,3)
        # Cap only the brightest tail of very small emitters to limit fireflies.
        ret[i:i+size]=np.minimum(rgb,1.72).mean(axis=1)
    return ret
def bake(samples):
    scene=Scene(); lobe=directions(samples)
    source=(W/'world.bin').read_bytes();orig=hashlib.sha256(source).hexdigest()
    prior=W/'scatter-check.json'
    if prior.exists() and json.loads(prior.read_text())['output_sha256']==orig:
        raise ValueError('This buffer is already baked. Run build.py before scatter.py.')
    start=time.monotonic();out=bytearray(source)
    rows=[];rays=0
    for j,(b,p,R) in enumerate(scene.blocks):
        (v,n,colour,uv),t=read(source,b,False)
        if b['mat']['emission']>0:continue
        # Interpolate one sample set for vertices that differ only by UV seams.
        v=np.ascontiguousarray(v@R.T+p,dtype='f')
        normal=unit(np.ascontiguousarray(n@R.T,dtype='f'))
        q=np.ascontiguousarray(np.column_stack([v,normal]).astype(np.float32)).view('V24')
        _,ix,remap=np.unique(q,return_index=True,return_inverse=True)
        L=gather(scene,v[ix],normal[ix],lobe)[remap.reshape(-1)]
        before=(colour[:,:3]/255.)**2*2.
        interior=(v[:,1]>-.25)&(v[:,1]<3.9)&(((abs(v[:,0])<18.15)&(abs(v[:,2])<5.1))|((abs(v[:,0])<6.18)&(v[:,2]>4.9)&(v[:,2]<27.1)))
        # Preserve the masked fixture terms and a modest fill for higher bounces.
        # An occluded vertex receives less fill as well as less bounced light.
        fill=np.where(interior[:,None],.143,.058)
        indirect=before-np.minimum(before*.55,fill)+L*np.where(interior[:,None],.64,.82)
        assert np.isfinite(indirect).all() and indirect.min()>=0., (j,indirect.min())
        encoded=np.rint(np.clip(np.sqrt(indirect*.5),.001,1.)*255.).astype('u1')
        offset=b['offset']+b['vc']*15
        dst=np.frombuffer(out,'u1',b['vc']*4,offset).reshape(-1,4)
        dst[:,:3]=encoded
        rays+=len(ix)*samples
        rows.append([len(ix),len(v),before.mean(),L.mean(),indirect.mean(),int(np.count_nonzero(encoded==255))])
        if j%15==0:print('Diffuse',j,'/',len(scene.blocks),rays,'directions',round(time.monotonic()-start,1),'s',flush=True)
    data=np.array(rows)
    result=dict(basis='deterministic cosine-weighted hemisphere',samples=samples,directions=rays,
      unique_samples=int(data[:,0].sum()),vertices=int(data[:,1].sum()),
      mean_indirect_no_bounce=round(float(np.average(data[:,2],weights=data[:,1])),6),
      mean_irradiance_received=round(float(np.average(data[:,3],weights=data[:,1])),6),
      mean_indirect_after_bounce=round(float(np.average(data[:,4],weights=data[:,1])),6),
      saturated_channels=int(data[:,5].sum()),input_sha256=orig,output_sha256=hashlib.sha256(out).hexdigest())
    (W/'world.bin').write_bytes(out)
    (W/'scatter-check.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result),flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--samples',type=int,default=96)
    bake(a.parse_args().samples)
