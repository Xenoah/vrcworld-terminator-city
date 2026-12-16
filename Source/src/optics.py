"""Local radiance probes, traced from the actual corpus of Blender surfaces.
The map omits dynamic bodies, glass and decals. No atmosphere or starfield.
Source world is right-handed / Y up, with coordinates in metres.
"""
import numpy as np
from pathlib import Path
import json,sys,hashlib,time,math,argparse
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial.transform import Rotation
from runtime import read
from build import rtcore_scene,mesh_construction,unit
W=Path(__file__).resolve().parents[1]/'working'
PROBES=[('road',(0,1.2,-13)),('observation',(0,1.61,0)),('habitat',(0,1.58,16.4)),('lock',(-.4,1.52,24)),
        ('east',(34.4,1.65,-21.4)),('field',(-1,-1.10,53)),('tunnel',(0,1.58,7.5)),('deck',(-5,1.58,32.))]
def linear(col):
    a=np.array(col,dtype=np.float32)/255.
    return np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)
class Scene:
    def __init__(self):
        raw=(W/'world.bin').read_bytes()
        self.world=data=json.loads((W/'world.json').read_text());sun=self.sun=np.array(data['sun'],'f')
        self.blocks=[]
        def node(n,pos=np.zeros(3),r=np.eye(3)):
            p=pos+r@np.array(n['p']);R=r@Rotation.from_quat(n['q']).as_matrix()
            if n['anim']:return
            for b in n['mesh']:
                m=b['mat']
                if m['id'] in ('glass','earth') or m['tex']=='glyph':continue
                self.blocks.append((b,p,R))
            for child in n['kids']:node(child,p,R)
        for n in data['nodes']:node(n)
        self.solid=rtcore_scene.EmbreeScene()
        xyz=[];tri=[];normal=[];light=[];material=[];count=0;self.textures={};artist=[]
        for i,(b,p,R) in enumerate(self.blocks):
            (v,n,c,uv),t=read(raw,b,False)
            mat=b['mat'];m=mat['tex']
            xyz.append((v@R.T+p).astype('f'))
            normal.append(unit((n@R.T).astype('f')))
            light.append((c[:,:3].astype('f')/255.)**2*2.)
            tri.append(t+count);count+=len(v)
            if m and m not in self.textures:
                self.textures[m]=linear(np.asarray(Image.open(W/'maps'/(m+'.png')).convert('RGB'))).mean(axis=(0,1),dtype=np.float64)
            albedo=linear(list(bytes.fromhex(mat['color'].lstrip('#'))))*self.textures.get(m,1.)
            artist.append([*albedo,mat['metal'],mat['rough'],mat['emission']])
            material.append(np.full(len(t),i,dtype=np.int32))
        self.colours=np.array(artist,dtype='f');self.mats=np.concatenate(material)
        self.verts=np.concatenate(xyz);self.tri=np.concatenate(tri);self.norm=np.concatenate(normal);self.light=np.concatenate(light)
        self.triangles=mesh_construction.TriangleMesh(self.solid,np.ascontiguousarray(self.verts[self.tri],dtype='f'))
        self.suncolour=np.array([2.09,2.,1.86],'f')
        self.solid.run(np.array([[-12,10,0]],'f'),np.array([[0,-1,0]],'f'))
    def trace(self,o,d,highlights=True):
        hits=self.solid.run(o,d,output=1);ok=hits['primID']>=0
        rgb=np.zeros((len(o),3),'f')
        if not np.any(ok):return rgb
        i=hits['primID'][ok]
        u=hits['u'][ok];v=hits['v'][ok]
        xyz=o[ok]+d[ok]*hits['tfar'][ok,None]
        tri=self.tri[i]
        # Grazing hits on thin bevels can return barycentrics slightly outside the face.
        # Use a convex combination to avoid negative light when corner values differ.
        weights=np.clip(np.column_stack([1.-u-v,u,v]),0.,1.)
        weights/=np.maximum(1.e-16,weights.sum(axis=1,keepdims=True))
        normals=unit(np.einsum('ij,ijk->ik',weights,self.norm[tri]))
        normals[np.sum(d[ok]*normals,axis=1)>0]*=-1
        lighting=np.einsum('ij,ijk->ik',weights,self.light[tri])
        mat=self.colours[self.mats[i]]
        base=mat[:,:3]
        m=mat[:,3:4];r=mat[:,4:5];e=mat[:,5:6]
        cosine=np.maximum(0.,normals@self.sun)
        mask=cosine>.0
        if mask.any():
            cosine[mask]*=self.solid.run(np.ascontiguousarray(xyz[mask]+normals[mask]*.009,'f'),np.tile(self.sun,(mask.sum(),1)))<0
        inc=cosine[:,None]*self.suncolour[None,:]
        value=base*((1.-.93*m)*inc+lighting*(1.-.69*m)+e)
        if highlights:
            h=unit(self.sun-d[ok])
            k=np.maximum(.12,r)**4
            c=np.clip((h*normals).sum(1,keepdims=True),0.,1.)
            spec=.25*k/(1.+c*c*(k-1.))**2
            value+=np.minimum(2.,spec)*(base*m+.04*(1.-m))*inc
        assert np.isfinite(value).all() and value.min()>=0.
        rgb[ok]=value
        return rgb

def panorama(s,p,width,samples):
    h=width//2
    rgb=np.zeros((h,width,3),'f')
    for iy in range(samples):
        y=math.pi*(.5-(np.arange(h,dtype='f')+(iy+.5)/samples)/h)
        for ix in range(samples):
            x=2.*math.pi*((np.arange(width,dtype='f')+(ix+.5)/samples)/width-.5)
            cos,up=np.cos(y),np.sin(y)
            dirs=np.stack([np.outer(cos,np.cos(x)),np.broadcast_to(up[:,None],(h,width)),np.outer(cos,np.sin(x))],axis=2).reshape(-1,3)
            for a in range(0,len(dirs),60000):
                d=np.ascontiguousarray(dirs[a:a+60000],'f')
                origin=np.broadcast_to(np.array(p,'f'),d.shape).copy()
                rgb.reshape(-1,3)[a:a+len(d)]+=s.trace(origin,d)
    return rgb/(samples*samples)

def atlas(scene,samples):
    canvas=np.zeros((1024,2048,3),np.uint8)
    records=[]
    start=time.monotonic()
    for j,(key,origin) in enumerate(PROBES):
        p=panorama(scene,origin,504,samples)
        x=(j%4)*512;y=(j//4)*512
        # Every level has a 2px guard. The two rows use identical tile coordinates.
        # base y=0, then quadrants y=256, x=0,256,386,454, etc.
        for i,(dx,dy,width,sigma) in enumerate([(0,0,504,.4),(0,256,248,1.8),(256,256,120,5.9),(384,256,56,13.1),(448,256,24,29.),(480,256,12,57.)]):
            height=width//2
            b=gaussian_filter(p,sigma=(sigma,sigma,0.),mode=('reflect','wrap','nearest'))
            xs=np.floor((np.arange(width)+.5)*p.shape[1]/width).astype('i')
            ys=np.floor((np.arange(height)+.5)*p.shape[0]/height).astype('i')
            a=b[ys][:,xs]
            pad=np.pad(np.pad(a,((0,0),(2,2),(0,0)),mode='wrap'),((2,2),(0,0),(0,0)),mode='edge')
            canvas[y+dy:y+dy+height+4,x+dx:x+dx+width+4]=np.rint(np.sqrt(np.clip(pad/4.,0.,1.))*255.).astype('u1')
        r=dict(region=key,centre=origin,directions=p.shape[0]*p.shape[1]*samples*samples,
               mean_energy=round(float(np.mean(p)),5),black_fraction=round(float(np.mean(np.max(p,axis=2)==0)),5))
        print(round(time.monotonic()-start,2),r,flush=True)
        records.append(r)
    path=W/'maps'/'reflections.png'
    Image.fromarray(canvas).save(path)
    rec=dict(static_triangles=len(scene.tri),panoramas=records,lobes=6,encoding='RGB 8 bit sqrt(L/4), no colour conversion',
             width=canvas.shape[1],height=canvas.shape[0],sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    (W/'optics-check.json').write_text(json.dumps(rec,indent=2))
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--samples',type=int,default=2);args=ap.parse_args()
    atlas(Scene(),args.samples)
