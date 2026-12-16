"""Terminator City. Metre, Y-up, right-handed geometry authoring kernel."""
from collections import defaultdict
from functools import lru_cache
from math import pi,cos,sin
import numpy as np
from scipy.spatial.transform import Rotation

F=np.float32
I=np.eye(3)
ZERO=np.zeros(3)
def unit(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-15)
def rot(r=None):
    if r is None: return I
    a=np.asarray(r,float)
    if a.shape==(3,3): return a
    return Rotation.from_euler('XYZ',a,degrees=True).as_matrix()
def basis(v):
    w=unit(np.array(v,float))
    u=unit(np.cross(I[np.argmin(abs(w))],w))
    return np.column_stack([u,np.cross(w,u),w])
def unify(q):
    return np.asarray(q).tolist()
def color(m):
    return m if not isinstance(m,list) else tuple(m)
@lru_cache(64)
def circ(n):
    a=np.arange(n)*2*pi/n
    return np.column_stack([np.cos(a),np.sin(a)])
@lru_cache(4)
def boxorder(bevel):
    # corner signs, locally major (outward) axis, triangle indices
    from itertools import product
    v=[]; ax=[]; tri=[]
    def face(points,n):
        a,b,c=[np.array(v[i],float)*2+np.array(ax[i]) for i in points[:3]]
        if np.dot(np.cross(b-a,c-a),n)<0: points=points[::-1]
        for i in range(1,len(points)-1): tri.append([points[0],points[i],points[i+1]])
    for sign in product((-1,1),repeat=3):
        for a in (range(3) if bevel else [0]):
            v.append(sign); ax.append(tuple(I[a]*sign[a]))
    for i in range(3):
        j,k=(i+1)%3,(i+2)%3
        for s in (-1,1):
            points=[a for a,x in enumerate(v) if x[i]==s and (not bevel or ax[a][i]!=0)]
            points.sort(key=lambda a: np.arctan2(v[a][j],v[a][k]))
            face(points,I[i]*s)
        if bevel:
            for sj,sk in product((-1,1),repeat=2):
                q=[a for a,x in enumerate(v) if x[j]==sj and x[k]==sk and ax[a][i]==0]
                face([q[0],q[1],q[3],q[2]],sj*I[j]+sk*I[k])
    if bevel:
        for x in range(0,24,3): face([x,x+1,x+2],v[x])
    return np.array(v),np.array(ax),np.array(tri,np.int32)
@lru_cache(64)
def band(n):
    a=np.arange(n,dtype=np.int32); b=(a+1)%n
    return np.concatenate((np.stack([a,b,b+n],axis=1),np.stack([a,b+n,a+n],axis=1)))
@lru_cache(64)
def disc(n):
    return np.array([[0,i,i+1] for i in range(1,n-1)],np.int32)
class Part:
    def __init__(self,name='TC',p=ZERO,r=None):
        self.name=name
        self.p=np.array(p,float); self.r=rot(r)
        self.meshes=defaultdict(list)
        self.lights=[]; self.solids=[]; self.kids=[]; self.anim=None
    def child(self,name,p=(0,0,0),r=None):
        g=Part(name,p,r); self.kids.append(g)
        return g
    def animate(self,axis,keys,mode='ease'):
        assert self.anim is None and axis in ('x','y','z','rx','ry','rz')
        k=np.array(keys,float)
        assert k[0,0]==0 and (np.diff(k[:,0])>0).all()
        self.anim=dict(axis=axis,keys=k.tolist(),mode=mode if isinstance(mode,str) else unify(mode))
    def light(self,p,color,intensity,range):
        self.lights.append((np.array(p),color,float(intensity),float(range)))
    def solid(self,name,p,size,r=None):
        assert min(size)>0
        self.solids.append((name,np.array(p),np.array(size),rot(r)))
    def mesh(self,m,verts,faces,uv=None,normals=None):
        v=np.asarray(verts,dtype=F); t=np.asarray(faces,dtype=np.int32)
        if not len(v) or not len(t): return
        assert t.ndim==2 and t.shape[-1]==3 and v.shape[-1]==3
        if uv is not None: uv=np.asarray(uv,dtype=F)
        if normals is not None: normals=np.asarray(normals,dtype=F)
        self.meshes[color(m)].append((v,t,uv,normals))
    def box(self,m,p,size,r=None,b=0):
        q=np.asarray(size,float)*.5
        if q.min()<=0: raise ValueError(('bad size',size,m,p))
        b=min(q.min()*.9,b)
        v,n,f=boxorder(b>0)
        self.mesh(m,(v*(q-b)+n*b)@rot(r).T+p,f)
    def cyl(self,m,a,b,rad,n=12,rad2=None,cap=True):
        d=np.asarray(b,float)-a
        h=np.linalg.norm(d)
        if h<1e-7: return
        r2=rad if rad2 is None else rad2
        u=basis(d)
        c=circ(n)@u[:,:2].T
        A=c*rad+a; B=c*r2+b
        normals=unit(c+u[:,2]*((rad-r2)/h))
        self.mesh(m,np.vstack((A,B)),band(n),normals=np.tile(normals,(2,1)))
        if cap:
            self.mesh(m,A,disc(n)[:,::-1],normals=np.tile(-u[:,2],(n,1)))
            self.mesh(m,B,disc(n),normals=np.tile(u[:,2],(n,1)))
    def pipe(self,m,points,rad,n=8):
        pts=np.asarray(points,float)
        pts=pts[np.r_[True,np.linalg.norm(np.diff(pts,axis=0),axis=1)>1e-6]]
        if len(pts)<2:return
        v=unit(np.diff(pts,axis=0))
        w=unit(np.concatenate([[v[0]],v])+np.concatenate([v,[v[-1]]]))
        c=circ(n)@basis(v[0])[:,:2].T
        vs=[]; ns=[]
        for i,d in enumerate(w):
            o=v[max(0,i-1)]
            miter=c-np.outer((c@d)/max(np.dot(d,o),.1),o)
            vs.append(pts[i]+miter*rad);ns.append(unit(miter))
            if i<len(v): c=unit(miter-np.outer(miter@v[i],v[i]))
        self.mesh(m,np.concatenate(vs),np.concatenate([band(n)+i*n for i in range(len(pts)-1)]),normals=np.concatenate(ns))
        self.mesh(m,vs[0],disc(n)[:,::-1]);self.mesh(m,vs[-1],disc(n))
    def ring(self,m,p,normal,rad,tube,n=24,k=6):
        R=basis(normal);c=circ(n)@R[:,:2].T; q=circ(k)
        ns=q[None,:,0,None]*c[:,None,:]+q[None,:,1,None]*R[:,2]
        vs=c[:,None,:]*rad+ns*tube+p
        self.mesh(m,vs.reshape(-1,3),np.concatenate([(band(k)[:,::-1]+j*k)%(n*k) for j in range(n)]),normals=ns.reshape(-1,3))
    def ball(self,m,p,size,n=12,k=6,r=None):
        w=np.linspace(-pi/2,pi/2,k+1)[1:-1]
        c=circ(n)[None,:,:]*np.cos(w)[:,None,None]
        v=np.concatenate((c,np.repeat(np.sin(w)[:,None,None],n,1)),axis=2).reshape(-1,3)
        j=len(v); v=np.vstack((v,[0,0,-1],[0,0,1]))
        tri=[band(n)+i*n for i in range(k-2)]
        tri+= [np.array([[j,(i+1)%n,i] for i in range(n)]),np.array([[j+1,j-n+i,j-n+(i+1)%n] for i in range(n)])]
        self.mesh(m,v*(np.asarray(size)*.5)@rot(r).T+p,np.concatenate(tri),normals=unit(v/size)@rot(r).T)
    def label(self,text,p,w,h,r=None,m='ink',align='center'):
        text=str(text).upper()
        if not text:return
        a=min(h,w/(.69*len(text)))
        x={'left':-w/2,'center':-.69*a*len(text)/2,'right':w/2-.69*a*len(text)}[align]
        vs=[]; uv=[]; tri=[]
        for i,ch in enumerate(text):
            if ch==' ':continue
            k=ord(ch)-32 if 32<=ord(ch)<128 else 31
            u,v=k%16/16,1-(k//16+1)/6
            z=len(vs); tri.extend([[z,z+1,z+2],[z,z+2,z+3]])
            for f,g in ((0,0),(1,0),(1,1),(0,1)):
                vs.append([x+.69*a*(i+f),a*(g-.5),0]); uv.append([u+(.01+f*.98)/16,v+(.01+g*.98)/6])
        if tri:self.mesh('type_'+m,np.array(vs)@rot(r).T+p,tri,uv)
    def walk(self):
        yield self
        for g in self.kids:yield from g.walk()
    def count(self):
        return sum(len(t) for g in self.walk() for group in g.meshes.values() for _,t,_,_ in group)
    def collect(self):
        """Flatten only rigid static transforms, retaining every animated pivot."""
        out=[]
        def visit(g,root,p,R,part):
            p=p+R@g.p; R=R@g.r
            if not root or g.anim:
                part=g.name
                root={'name':part,'p':unify(p),'q':Rotation.from_matrix(R).as_quat().tolist(),'anim':g.anim,'geometry':defaultdict(list),'solids':[],'lights':[],'kids':[]}
                out.append(root)
                p,R=ZERO,I
            for m,objects in g.meshes.items():
                root['geometry'][m].extend((v@R.T+p,t,uv,N@R.T if N is not None else N) for v,t,uv,N in objects)
            for name,c,size,rr in g.solids:
                root['solids'].append(dict(name=name,p=unify(R@c+p),size=unify(size),q=Rotation.from_matrix(R@rr).as_quat().tolist()))
            for c,col,pow,ran in g.lights:
                root['lights'].append(dict(p=unify(R@c+p),color=col,power=pow,range=ran))
            for kid in g.kids:
                v=visit(kid,root,p,R,part)
                if kid.anim:root['kids'].append(v)
            return root
        return visit(self,None,ZERO,I,None)

if __name__=='__main__':
    for name in ['box','ring','pipe','ball','cyl']:
        s=Part()
        if name=='box':s.box('a',ZERO,[3,4,5],b=.1)
        if name=='ring':s.ring('a',ZERO,I[1],2,.2)
        if name=='pipe':s.pipe('a',[I[0],ZERO,I[1]],.1)
        if name=='ball':s.ball('a',ZERO,[3,4,5])
        if name=='cyl':s.cyl('a',-I[0],I[0],.75,rad2=.34)
        for v,t,_,N in s.meshes['a']:
            a,b,c=v[t].transpose(1,0,2)
            normals=unit(np.cross(b-a,c-a))
            q=(normals*(N[t[:,0]] if N is not None else a)).sum(1)
            print(name,len(t),round(q.min(),4),round(q.max(),4))
