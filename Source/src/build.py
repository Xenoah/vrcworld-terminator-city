"""Build once, feed the same binary buffers to the viewer and Unity."""
from pathlib import Path
from time import perf_counter as now
from collections import defaultdict
import json,sys,os,zlib,base64,argparse,importlib
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'working'/'pylib'))
from embreex import rtcore_scene,mesh_construction
from fabricate import *
from surfaces import mat,generate,sky
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'working'
SUN=unit(np.array([-.77,.38,.52]))
ORIGIN=np.array([0.,0.,-21.])
U=unit(np.cross([0.,1.,0.],SUN))
V=np.cross(SUN,U)
extent=105.
CUSTOM={}
def model(objects,m):
    vs=[]; ns=[]; us=[]; ts=[]; count=0
    for v,t,uv,n in objects:
        if n is None:
            if uv is not None:uv=uv[t.ravel()]
            v=v[t.ravel()];t=np.arange(len(v),dtype=np.int32).reshape(-1,3)
            a,b,c=v[::3],v[1::3],v[2::3]
            n=np.repeat(unit(np.cross(b-a,c-a)),3,axis=0)
        if uv is None:
            axis=np.argmax(abs(n),axis=1)
            uv=np.where((axis==0)[:,None],v[:,[2,1]],np.where((axis==1)[:,None],v[:,[0,2]],v[:,[0,1]]))
            uv=uv/(8 if m['tex']=='fines' else (2 if m['tex']=='deck' else 1.4))
        vs.append(v);ns.append(n);us.append(uv);ts.append(t+count);count+=len(v)
    v=np.concatenate(vs).astype('f');n=unit(np.concatenate(ns)).astype('f');uv=np.concatenate(us).astype('f');t=np.concatenate(ts)
    a,b,c=v[t].transpose(1,0,2)
    valid=np.sum(np.cross(b-a,c-a)**2,axis=1)>1.e-17
    t=t[valid]
    assert np.isfinite(v).all() and np.isfinite(n).all() and np.isfinite(uv).all() and t.min()>=0 and t.max()<len(v)
    q=np.ascontiguousarray(np.round(np.column_stack([v,n,uv])*1.e5).astype('i')).view('V32')
    _,ind,inv=np.unique(q,return_index=True,return_inverse=True)
    if len(ind)<len(q)*.98:
        v=v[ind];n=n[ind];uv=uv[ind];t=inv.reshape(-1)[t].astype('i')
    # Modifier evaluation can emit collapsed bevel edges. Remove zero-area
    # faces after welding and use a geometric normal where an evaluated split normal vanishes.
    a,b,c=v[t].transpose(1,0,2)
    face=np.cross(b-a,c-a)
    valid=np.sum(face**2,axis=1)>1.e-17
    t=t[valid];face=face[valid]
    used,rev=np.unique(t,return_inverse=True)
    v=v[used];n=n[used];uv=uv[used];t=rev.reshape(-1,3).astype('i')
    for i in range(3):
        missing=np.linalg.norm(n[t[:,i]],axis=1)<.5
        n[t[missing,i]]=unit(face[missing])
    return v,n,uv,t

def flatten(parts):
    def batch(b,p=ZERO,R=I,dynamic=False):
        p=p+R@b['p']; R=R@Rotation.from_quat(b['q']).as_matrix()
        dynamic=dynamic or b['anim']!=None
        b['mesh']=[]
        lamps=[dict(L,p=(p+R@np.array(L['p'])).tolist()) for L in b['lights']] if dynamic else []
        for m,objects in b.pop('geometry').items():
            surface=mat(m);surface=CUSTOM.get(surface['id'],surface)
            v,n,uv,t=model(objects,surface)
            obj={'mat':surface,'vc':len(v),'tc':len(t)}
            if lamps:obj['moving_lamps']=lamps
            b['mesh'].append(obj)
            yield obj,v,n,uv,t,p,R,dynamic
        for kid in b['kids']:yield from batch(kid,p,R,dynamic)
    for b in parts:yield from batch(b)

def visibility(scene,o,n,rng,nsamp):
    if nsamp==0:return np.ones(len(o),'f')
    visibility=np.zeros(len(o),'f')
    for _ in range(nsamp):
        q=rng.standard_normal(o.shape,dtype=np.float32)
        rays=np.ascontiguousarray(unit(n+unit(q)),dtype='f')
        distance=scene.run(o,rays,query='DISTANCE')
        visibility+=np.minimum(1.,np.sqrt(distance*.77))
    return visibility/nsamp
def illumination(scene,v,n,lights,rng,nsamp,dynamic):
    if len(v)>160000:
        return np.concatenate([illumination(scene,v[i:i+160000],n[i:i+160000],lights,rng,nsamp,dynamic) for i in range(0,len(v),160000)])
    v=np.ascontiguousarray(v,'f'); n=np.ascontiguousarray(n,'f')
    o=np.ascontiguousarray(v+n*.007,'f')
    direct=(scene.run(o,np.tile(SUN.astype('f'),(len(o),1)))<0).astype('f') if not dynamic else np.ones(len(v),'f')
    ao=visibility(scene,o,n,rng,nsamp)
    indoor=(abs(v[:,0])<18.12)&(abs(v[:,2])<5.07)&(v[:,1]>-.18)
    indoor|=(abs(v[:,0])<6.2)&(v[:,2]>4.92)&(v[:,2]<27.1)&(v[:,1]>-.18)
    floorLight=np.clip(1.-np.maximum(0,n[:,1]),.15,1.)
    light=(np.array([.031,.037,.047]) + floorLight[:,None]*[.061,.058,.055])*ao[:,None]**1.46
    light[indoor]+=np.array([.084,.097,.124])*ao[indoor,None]**1.32
    if dynamic:
        light[~indoor]+=np.array([.072,.075,.08])
    for l in lights:
        dist2=np.sum((v-np.array(l['p'],dtype='f'))**2,axis=1)
        mask=dist2<l['range']**2
        if not mask.any():continue
        delta=np.ascontiguousarray(np.array(l['p'],dtype='f')-o[mask])
        d=np.linalg.norm(delta,axis=1);ray=unit(delta)
        falloff=(1.-(d/l['range'])**2).clip(0,1)**2
        cosine=np.maximum(0,(n[mask]*ray).sum(1))
        if not dynamic:
            cosine*=scene.run(np.ascontiguousarray(o[mask]),ray,query='DISTANCE')>d-.025
        col=(np.array(list(bytes.fromhex(l['color'].strip('#'))))/255.)**1.85
        light[mask]+=((.68*cosine+.145*ao[mask])*falloff*l['power']/(1.32+d*d))[:,None]*col[None,:]
    return np.column_stack([np.sqrt(light*.5).clip(.001,1),direct])

def shadow(scene,N):
    # Square orthographic sun depth, two uncompressed bytes packed in RG, bottom-left UV.
    from PIL import Image
    pixels=np.zeros((N,N,3),np.uint8)
    for top in range(0,N,128):
        y,x=np.mgrid[top:min(N,top+128),:N].reshape(2,-1)
        x=(x+.5)/N*2-1;y=1-(y+.5)/N*2
        o=ORIGIN+SUN*185.+extent*(x[:,None]*U+y[:,None]*V)
        d=scene.run(np.ascontiguousarray(o,'f'),np.tile(-SUN.astype('f'),(len(o),1)),query='DISTANCE')
        Z=np.rint(np.minimum(1,d/370)*65535).astype(int).reshape(-1,N)
        pixels[top:top+128,:,0]=Z//256;pixels[top:top+128,:,1]=Z%256
    Image.fromarray(pixels).save(WORK/'maps'/'light.png',compress_level=3)

def compile(args):
    start=now()
    def log(*a): print(f'{now()-start:6.2f}',*a,flush=True)
    WORK.mkdir(parents=True,exist_ok=True)
    if args.maps or not (WORK/'maps'/'earth.png').exists():generate(WORK/'maps')
    if args.recipes:
        parts=[]
        for f in args.modules.split(','):
            s=Part(f)
            if f=='earth':sky(s)
            else:importlib.import_module(f).build(s)
            parts.append(s.collect());log(f,s.count())
            del s
    else:
        # Blender export is the production path. No procedural remodelling at this stage.
        j=json.loads((WORK/'authored.json').read_text());parts=j['modules']
        CUSTOM.update(j['materials'])
        with np.load(WORK/'authored.npz',allow_pickle=False) as packed:
            def populate(g):
                geo={}
                for key,tag in g.pop('geometry'):
                    v=packed[tag+'v'];t=np.arange(len(v),dtype='i').reshape(-1,3)
                    geo[tuple(key) if isinstance(key,list) else key]=[(v,t,packed[tag+'u'],packed[tag+'n'])]
                g['geometry']=geo
                for child in g['kids']:populate(child)
            for g in parts:populate(g);log('Blender',g['name'])
    entries=list(flatten(parts))
    log('Objects',len(entries),'verts',sum(len(k[1]) for k in entries),'tris',sum(len(k[4]) for k in entries))
    scene=rtcore_scene.EmbreeScene()
    static=[(v@R.T+p)[t] for obj,v,n,uv,t,p,R,dyn in entries if not dyn and obj['mat']['id'] not in ('glass','earth') and obj['mat']['tex']!='glyph']
    mesh=mesh_construction.TriangleMesh(scene,np.concatenate(static).astype('f'))
    del static
    lights=[l for g in parts for l in g['lights']]
    log('Lights',len(lights))
    shadow(scene,args.shadow)
    log('Shadow',args.shadow)
    rng=np.random.default_rng(403)
    with open(WORK/'world.bin','wb') as raw:
        for i,(obj,v,n,uv,t,p,R,dynamic) in enumerate(entries):
            m=obj['mat']
            # Attached lamps illuminate only their own rigidly moving exterior.
            active=lights+obj.pop('moving_lamps',[])
            col=illumination(scene,v@R.T+p,n@R.T,active,rng,args.ao,dynamic)
            obj['offset']=raw.tell()
            raw.write(v.astype('<f').tobytes())
            raw.write(np.rint(n*127).astype('i1').tobytes())
            raw.write(np.rint(col*255).astype('u1').tobytes())
            raw.write(np.rint(np.clip(uv,-1023,1023)*8192).astype('<i').tobytes())
            raw.write(t.astype('<u4').tobytes())
            if i%100==0:log('Batch',i)
    data=dict(nodes=parts,sun=SUN.tolist(),axisU=U.tolist(),axisV=V.tolist(),origin=ORIGIN.tolist(),extent=extent,shadow=args.shadow)
    (WORK/'world.json').write_text(json.dumps(data,separators=(',',':')))
    log('Complete')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--modules',default='terrain,colony,communications,rover,station,quarters,freight,viaduct,transect,earth')
    parser.add_argument('--shadow',type=int,default=3072)
    parser.add_argument('--ao',type=int,default=8)
    parser.add_argument('--maps',action='store_true')
    parser.add_argument('--recipes',action='store_true',help='Geometry unit test, without Blender edits')
    compile(parser.parse_args())
