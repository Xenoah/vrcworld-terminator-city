"""Horizon logistics | Ibis 12 and the east cargo apron.

Native Blender 4.3 BMesh. Scene units are metres. Call model(ctx) in a station
authoring session with a Collection, a root object, mat(key) and ground(x,z).
The installation is static and silent. Front is local -Y, deck datum Z = 0.
"""
from math import radians, pi, sin, cos, atan2, sqrt
from random import Random
import bpy
import bmesh
from mathutils import Matrix, Vector

SITE=(67.,62.)
HEADING=radians(-111.)
PAD_RADIUS=11.42
LEG_RADIUS=6.14

def _radial(a,r,z):
    return Vector((r*cos(a),r*sin(a),z))


def _move(offset,vector):
    return Vector(offset)+Vector(vector)


def _cut(w,d,c):
    return [(-w/2+c,-d/2),(w/2-c,-d/2),(w/2,-d/2+c),(w/2,d/2-c),
            (w/2-c,d/2),(-w/2+c,d/2),(-w/2,d/2-c),(-w/2,-d/2+c)]


class _Frame:
    def __init__(self,ctx):
        self.ctx=ctx
        self.rotation=Matrix.Rotation(HEADING,3,'Z')
        self.x,self.z=SITE
        # Sample the pad rim and the interior against the real terrain.
        ys=[self.ground((0,0))]
        for r in [3.,6.,9.,PAD_RADIUS]:
            for i in range(32):
                ys.append(self.ground((r*cos(i*pi/16),r*sin(i*pi/16))))
        self.level=max(ys)+.182
        self.skirt=min(ys)-self.level-.154

    def ground(self,point):
        u,v,_=self.rotation@Vector((*point,0.))
        return float(self.ctx.ground(self.x+u,self.z-v))


class _Batch:
    """An editable multi-material component. All vertices are built locally."""
    def __init__(self,frame,title,offset=(0,0,0),basis=None):
        self.frame=frame
        self.name='Ibis 12 | '+title
        self.bm=bmesh.new()
        self.slots={}
        self.p=Vector(offset)
        self.R=Matrix.Identity(3) if basis is None else basis

    def index(self,m):
        if m not in self.slots:self.slots[m]=len(self.slots)
        return self.slots[m]

    def face(self,m,verts):
        f=self.bm.faces.new(verts)
        f.material_index=self.index(m)
        return f

    def skin(self,m,result):
        idx=self.index(m)
        for v in result['verts']:
            for f in v.link_faces:f.material_index=idx

    def box(self,m,p,size,R=None):
        M=Matrix.Translation(Vector(p))
        if R is not None:M=M@R.to_4x4()
        M=M@Matrix.Diagonal(Vector((*size,1.)))
        self.skin(m,bmesh.ops.create_cube(self.bm,size=1.,matrix=M))

    def beam(self,m,a,b,width,depth=None):
        a,b=Vector(a),Vector(b)
        d=b-a
        self.box(m,(a+b)*.5,(width,depth or width,d.length),
                 d.to_track_quat('Z','Y').to_matrix())

    def tube(self,m,a,b,r,n=10,r2=None,caps=True):
        a,b=Vector(a),Vector(b)
        d=b-a
        M=Matrix.Translation((a+b)*.5)@d.to_track_quat('Z','Y').to_matrix().to_4x4()
        self.skin(m,bmesh.ops.create_cone(self.bm,segments=n,cap_ends=caps,
                  cap_tris=False,radius1=r,radius2=r if r2 is None else r2,
                  depth=d.length,matrix=M))

    def drum(self,m,p,h,r,n=12,r2=None):
        self.tube(m,p,_move(p,(0,0,h)),r,n,r2)

    def sweep(self,m,points,r,n=6):
        """Closed, mitered service tube with shared end rings."""
        pts=list(map(Vector,points))
        dirs=[(b-a).normalized() for a,b in zip(pts,pts[1:])]
        u=dirs[0].orthogonal().normalized()
        prev=None
        for k,p in enumerate(pts):
            a=dirs[max(0,k-1)];b=dirs[min(k,len(dirs)-1)]
            v=a.cross(u).normalized()
            bis=(a+b).normalized()
            q=[]
            for i in range(n):
                t=2*pi*i/n
                vec=r*(u*cos(t)+v*sin(t))
                q.append(self.bm.verts.new(p+vec-a*(vec.dot(bis)/a.dot(bis))))
            if prev is not None:
                for i in range(n):self.face(m,[prev[i-1],prev[i],q[i],q[i-1]])
            else:self.face(m,q[::-1])
            prev=q;u=a.rotation_difference(b)@u
        self.face(m,prev)

    def loft(self,rows,base,top=None):
        """Build a closed stepped, chamfered pressure shell."""
        prev=None
        for points,mat in rows:
            q=[self.bm.verts.new(p) for p in points]
            if prev is None:self.face(base,q[::-1])
            else:
                for j in range(len(q)):self.face(mat,[prev[j-1],prev[j],q[j],q[j-1]])
            prev=q
        self.face(top or mat,prev)

    def pod(self,p,levels,top=None):
        x,y,z=p
        rows=[([(x+u,y+v,z+h) for u,v in _cut(w,d,c)],m)
              for h,w,d,c,m in levels]
        self.loft(rows,levels[0][4],top)

    def foil(self,p,r,h,seed,n=16,k=5):
        """Pleated blanket around a sealed cylinder with independently
        creased seams. An alternating triangulation catches raking light."""
        rnd=Random(seed)
        x,y,z=p
        prev=None
        for j in range(k+1):
            t=j/k
            row=[]
            for i in range(n):
                a=2*pi*(i+.146*(j%2))/n
                rad=r*(.943+.072*sin(pi*t)+rnd.uniform(-.031,.057))
                dy=rnd.uniform(-.203,.203) if j and j<k else 0.
                row.append(self.bm.verts.new((x+rad*cos(a),y+rad*sin(a),z+h*(t+dy/k))))
            if j:
                for i in range(n):
                    q=[prev[i-1],prev[i],row[i],row[i-1]]
                    if (i+j)%2:q=q[1:]+q[:1]
                    self.face('gold',q[:3]);self.face('gold',[q[0],q[2],q[3]])
            else:self.face('steel',row[::-1])
            prev=row
        self.face('steel',prev)

    def finish(self,bevel=None,repeat=None):
        frame=self.frame
        mesh=bpy.data.meshes.new(self.name)
        self.bm.normal_update()
        # Triplanar UV per polygon. Real plate grain and foil retain scale
        # in the Blender master as well as after the world mesh export.
        uv=self.bm.loops.layers.uv.new('Surface')
        for f in self.bm.faces:
            n=f.normal
            major=max(range(3),key=lambda i:abs(n[i]))
            u,v=((1,2),(0,2),(0,1))[major]
            for l in f.loops:
                p=l.vert.co
                l[uv].uv=(p[u]/1.4,p[v]/1.4)
        self.bm.to_mesh(mesh);self.bm.free()
        for key in self.slots:mesh.materials.append(frame.ctx.mat(key))
        mesh.update()
        ob=bpy.data.objects.new(self.name,mesh)
        frame.ctx.collection.objects.link(ob)
        ob.parent=frame.ctx.root
        ob.location=Vector((frame.x,-frame.z,frame.level))+frame.rotation@self.p
        ob.rotation_euler=(frame.rotation@self.R).to_euler()
        ob['assembly']='Ibis 12 | automated resupply'
        if bevel:
            mod=ob.modifiers.new('Machined edge','BEVEL')
            mod.width=bevel;mod.segments=1;mod.limit_method='ANGLE'
            mod.angle_limit=radians(36);mod.harden_normals=True
        if repeat:
            count,pitch=repeat
            mod=ob.modifiers.new('Wing panels','ARRAY')
            mod.count=count;mod.use_relative_offset=False
            mod.use_constant_offset=True;mod.constant_offset_displace=pitch
            mod.use_merge_vertices=False
        return ob


def _apron(f):
    b=_Batch(f,'01 • sintered pad')
    b.drum('basalt',(0,0,f.skirt),-f.skirt-.13,PAD_RADIUS,40,11.19)
    b.drum('steel',(0,0,-.147),.105,11.22,40,11.11)
    b.drum('deck',(0,0,-.081),.081,11.06,40)
    # Markings are light, flush faces, separated from the physical pad.
    def arc(m,r,width,z,lo,hi,n):
        rows=[]
        for j in range(n+1):
            t=lo+(hi-lo)*j/n
            q=[b.bm.verts.new(_radial(t,r+w,z)) for w in (-width/2,width/2)]
            if rows:b.face(m,[rows[-1][0],rows[-1][1],q[1],q[0]])
            rows.append(q)
    arc('carbon',8.96,.44,.009,0,2*pi,48)
    arc('grey',5.32,.089,.009,0,2*pi,40)
    for i in range(24):
        a=i*pi/12
        arc('ochre' if i%3 else 'frost',8.96,.187,.018,a+.019,a+pi/12-.019,3)
        arc('ink',10.48,.22,.009,a+.031,a+pi/12-.031,3)
        b.beam('steel',_radial(a,3.12,.006),_radial(a,8.66,.006),.029,.029)
        if i%3==0:
            b.beam('ochre',_radial(a,9.43,.017),_radial(a,10.13,.017),.11,.039)
            b.drum('ink',_radial(a,10.79,-.062),.232,.261,8,.22)
            b.drum('grey',_radial(a,10.79,.16),.147,.162,8)
            b.drum('amber' if i%2 else 'ice',_radial(a,10.79,.297),.148,.136,8,.108)
    b.finish()


def _gear(f,i):
    # Each shoe meets the common datum directly. The outer brace links to
    # the lower ring and the main ram has a separate exposed sliding rod.
    a=radians(45+i*90)
    b=_Batch(f,'02 • gear '+str(i+1),basis=Matrix.Rotation(a,3,'Z'))
    r=LEG_RADIUS
    b.drum('carbon',(r,0,0),.068,.86,12,.91)
    b.drum('grey',(r,0,.058),.143,.916,12,.739)
    b.drum('hull',(r,0,.186),.162,.736,12,.403)
    b.drum('steel',(r,0,.332),.182,.396,12,.32)
    for j in range(6):
        a=j*pi/3
        b.drum('nickel',(r+.604*cos(a),.604*sin(a),.194),.121,.072,6)
    b.tube('ink',(r,-.351,.49),(r,.351,.49),.243,10)
    p=Vector((r,0,.49));q=Vector((2.68,0,4.72))
    b.tube('nickel',p,p.lerp(q,.49),.169,10)
    b.tube('hull',p.lerp(q,.39),q,.259,10,.323)
    for t,m in [(.39,'ink'),(.46,'orange'),(.81,'steel')]:
        b.tube(m,p.lerp(q,t),p.lerp(q,t+.055),.323,10)
    b.tube('carbon',(2.69,-.531,4.67),(2.69,.531,4.67),.429,10)
    for k in [-1,1]:
        b.tube('ochre',(r,k*.306,.49),(r,k*.383,.49),.164,8)
        b.tube('grey',(2.69,k*.449,4.67),(2.69,k*.614,4.67),.356,8)
        b.tube('orange',(2.69,k*.593,4.67),(2.69,k*.661,4.67),.181,8)
        b.beam('steel',(2.61,k*1.27,2.99),(r,k*.193,.51),.18,.147)
        b.beam('hull',(2.48,k*1.34,3.01),(3.82,k*.951,2.15),.259,.21)
        b.tube('nickel',(2.67,k*.969,4.74),(4.81,k*.49,1.414),.033,5)
        b.tube('steel',(3.93,k*.873,2.08),(4.62,k*.112,2.35),.066,6)
        b.box('ink',(2.64,k*1.22,3.04),(.43,.41,.46))
    b.beam('steel',(3.812,-.95,2.163),(3.812,.95,2.163),.119,.12)
    b.tube('ochre',(4.5,-.375,2.492),(4.5,.375,2.492),.19,8)
    b.sweep('ink',[(2.68,.286,4.59),(3.4,.442,4.06),(4.61,.37,2.67),
              (4.811,.31,2.41),(5.02,.265,1.73),(6.14,.119,.56)],.055,6)
    b.finish()


def _hull(f):
    b=_Batch(f,'03 • pressure frame')
    b.drum('ink',(0,0,1.13),.246,1.41,16,1.58)
    b.drum('steel',(0,0,1.32),1.06,1.58,16,2.06)
    b.drum('gold',(0,0,2.31),.636,2.141,16,2.274)
    b.drum('steel',(0,0,2.83),.413,2.59,16,2.467)
    b.drum('carbon',(0,0,3.18),1.65,2.426,16)
    b.drum('ink',(0,0,4.69),.45,3.44,16)
    b.drum('hull',(0,0,5.05),.329,3.397,16,3.23)
    b.drum('steel',(0,0,5.29),3.4,1.79,12,1.62)
    b.drum('hull',(0,0,8.66),.72,1.81,12,1.628)
    b.drum('ink',(0,0,9.33),.18,1.719,12)
    b.drum('frost',(0,0,9.502),.49,1.733,12,1.35)
    b.drum('grey',(0,0,9.98),.147,1.36,12)
    b.drum('hull',(0,0,10.116),.32,1.17,12,.851)
    for j in range(8):
        a=j*pi*.25
        b.beam('hull',_radial(a,2.5,2.97),_radial(a,3.05,4.83),.247,.244)
        b.beam('grey',_radial(a,2.85,4.86),_radial(a,2.09,3.05),.188,.21)
        b.box('ink',_radial(a,3.35,4.95),(.45,.47,.42),Matrix.Rotation(a,3,'Z'))
        b.box('lamp' if j%2 else 'amber',_radial(a,3.591,4.97),(.083,.294,.162),Matrix.Rotation(a,3,'Z'))
        b.box('grey',_radial(a,1.72,8.96),(.19,.351,.89),Matrix.Rotation(a,3,'Z'))
    for i in range(4):
        a=i*pi*.5
        px,py,_=_radial(a,2.66,0)
        b.foil((px,py,2.698),.911,1.946,101+i,14,4)
        b.drum('grey',(px,py,2.628),.161,.93,12)
        b.drum('ink',(px,py,4.551),.173,.949,12)
        b.drum('steel',(px,py,3.57),.158,.997,12)
    b.finish()


def _cargo(f,side):
    """A pair of removable pallet pods with clamped thermal jackets."""
    R=Matrix.Rotation(side*pi/2,3,'Z')
    p=(side*2.37,.04,5.26)
    b=_Batch(f,'04 • outer container '+str(side),p,R)
    b.pod((0,0,0),[
        (0,2.83,1.89,.29,'steel'),(.32,3.17,2.279,.34,'grey'),
        (.52,3.17,2.279,.34,'ink'),(.68,3.03,2.113,.28,'hull'),
        (3.05,3.03,2.113,.28,'hull'),(3.31,3.17,2.18,.32,'grey'),
        (3.56,3.11,2.161,.32,'ink'),(3.84,2.63,1.76,.23,'frost')])
    b.box('ink',(0,-1.099,1.831),(2.24,.181,1.924))
    b.box('deck',(0,-1.216,1.813),(2.08,.09,1.739))
    b.box('teal' if side>0 else 'orange',(0,-1.288,2.34),(1.94,.087,.513))
    for i in range(3):
        b.box('steel',(0,-1.291,1.301+.221*i),(1.811,.124,.135))
    for k in [-1,1]:
        b.box('grey',(1.23*k,-.989,1.803),(.153,.464,2.53))
        b.box('orange',(1.232*k,-1.249,1.181),(.126,.117,.329))
        b.tube('nickel',(k*1.469,-.66,.466),(k*1.469,-.66,3.23),.127,7)
        for j in range(3):
            b.box('carbon',(k*1.472,-.61,.731+1.078*j),(.291,.451,.109))
        b.box('steel',(.78*k,0,3.891),(.24,1.61,.162))
        b.box('ochre',(.78*k,-.65,3.989),(.27,.24,.14))
    b.box('carbon',(0,.1,3.907),(1.151,1.269,.159))
    b.box('grey',(0,.1,4.021),(1.021,1.156,.124))
    b.box('ink',(0,-1.113,2.942),(1.877,.131,.24))
    b.box('ice',(0,-1.194,2.948),(1.612,.091,.093))
    # Forward-facing secondary latches. The lock is flush with the axial pod.
    b.box('grey',(-side*1.536,-.21,1.84),(.126,.69,1.916))
    b.box('ink',(-side*1.611,-.216,2.06),(.063,.536,1.169))
    b.box('orange',(-side*1.652,-.216,2.37),(.069,.437,.39))
    b.box('warm',(-side*1.653,-.21,1.698),(.068,.441,.091))
    for h in [1.926,2.049]:
        b.box('steel',(-side*1.658,-.218,h),(.058,.433,.063))
    b.finish()


def _freight(f):
    b=_Batch(f,'05 • cryogenic stores')
    for side in (-1,1):
        x=side*1.156
        b.foil((x,2.249,5.31),1.071,3.47,123+side,15,5)
        for z in [5.41,6.7,8.5]:
            b.drum('ink',(x,2.249,z),.154,1.182,14)
        b.drum('grey',(x,2.249,8.75),.151,1.09,14)
        b.drum('hull',(x,2.249,8.882),.4,1.064,14,.41)
        b.drum('steel',(x,2.249,9.26),.27,.359,10)
        b.sweep('nickel',[(x,2.249,9.473),(x,2.249,9.8),(x,1.97,10.08),
                   (x,.91,10.08),(x,.66,9.84)],.103,7)
        b.sweep('steel',[(x*1.73,2.56,5.41),(x*2.016,2.297,5.94),
                   (x*2.016,2.297,8.431),(x*1.74,2.378,8.882)],.129,7)
        b.beam('grey',(x*1.95,2.301,5.23),(x*1.94,2.301,8.874),.238)
    b.finish()
    b=_Batch(f,'06 • forward supply lock')
    b.pod((0,-2.471,5.244),[
        (0.,3.82,2.24,.3,'ink'),(.32,3.842,2.231,.36,'grey'),
        (.53,3.657,2.193,.37,'hull'),(3.617,3.657,2.193,.37,'hull'),
        (3.91,3.521,2.111,.37,'orange'),(4.139,3.421,1.854,.32,'orange'),
        (4.537,2.627,1.412,.24,'frost')])
    b.box('carbon',(0,-3.586,7.247),(2.89,.226,2.77))
    b.box('steel',(0,-3.687,7.247),(2.731,.227,2.65))
    b.box('seal',(0,-3.795,7.247),(2.417,.141,2.436))
    b.box('hull',(0,-3.866,7.247),(2.249,.114,2.233))
    b.box('orange',(0,-3.928,7.482),(1.846,.061,1.389))
    b.box('ink',(0,-3.93,6.513),(1.849,.071,.294))
    b.box('ice',(0,-3.972,6.551),(1.38,.037,.091))
    # Raised two-digit logistics marking, original geometry rather than text.
    for x,letters in [(-.485,'bc'),(.391,'abged')]:
        paths={'a':(0,.482,.591,.119),'b':(.247,.242,.13,.49),
               'c':(.247,-.242,.13,.49),'d':(0,-.482,.591,.119),
               'e':(-.247,-.242,.13,.49),'g':(0,0,.613,.127)}
        for code in letters:
            dx,dz,w,h=paths[code]
            b.box('frost',(x+dx,-3.966,7.484+dz),(w,.039,h))
    b.box('frost',(-.326,-3.965,7.892),(.279,.039,.138),Matrix.Rotation(-.43,3,'Y'))
    b.box('frost',(-.24,-3.966,7.002),(.441,.039,.113))
    for j in [-1,1]:
        b.box('steel',(j*1.621,-3.397,7.378),(.211,.448,3.03))
        b.box('ink',(j*1.687,-3.54,7.427),(.087,.181,2.932))
        for z in [6.14,7.86]:
            b.box('grey',(j*1.192,-3.852,z),(.451,.209,.219))
            b.box('ochre',(j*1.153,-3.981,z),(.251,.104,.147))
        b.tube('steel',(j*1.619,-3.037,8.245),(j*2.476,-1.051,5.391),.134,7)
        b.tube('nickel',(j*1.604,-2.709,9.024),(j*2.96,-1.081,5.297),.039,6)
        b.sweep('nickel',[(j*1.651,-3.144,6.107),(j*1.919,-2.969,6.384),
             (j*1.919,-2.969,8.715),(j*1.656,-2.781,9.181)],.092,6)
        b.box('ink',(j*1.321,-3.511,8.917),(.649,.399,.338))
        b.box('lamp',(j*1.319,-3.745,8.894),(.411,.136,.183))
    b.box('grey',(0,-3.471,5.349),(2.98,.839,.309))
    b.box('ink',(0,-3.914,5.332),(2.741,.104,.326))
    for i in range(9):
        b.box('ochre',((i-4)*.269,-3.979,5.328),(.14,.052,.249),Matrix.Rotation(.49,3,'Y'))
    b.finish()


def _wing(f,sign):
    # Hinges and deployment scaffolding remain in their landed positions.
    # Z rotation aims the array toward the western sun. The front grid is
    # divided into strings so foreshortening still reads at field distances.
    anchor=Vector((sign*4.16,-.033,8.409))
    b=_Batch(f,'07 • deployment trunnion '+str(sign))
    for j in [-1,1]:
        b.beam('hull',(sign*2.48,j*.72,6.661),(sign*4.14,j*.129,8.381),.242,.274)
        b.tube('grey',(sign*2.49,j*.74,8.748),(sign*4.142,j*.129,8.381),.113,7)
    b.tube('ink',(sign*3.791,-.034,8.408),(sign*4.361,-.034,8.408),.382,10)
    b.tube('orange',(sign*4.163,-.034,8.408),(sign*4.377,-.034,8.408),.334,10)
    b.finish()
    rot=Matrix.Rotation(radians(33.),3,'Z')@Matrix.Rotation(radians(-22.),3,'X')
    length=1.788
    p=anchor+rot@Vector((sign*1.329,0,0))
    b=_Batch(f,'08 • photovoltaic wing '+str(sign),p,rot)
    b.box('nickel',(0,0,0),(1.735,.133,2.983))
    b.box('ink',(0,-.056,0),(1.671,.103,2.944))
    for i in [0,1]:
        for j in range(3):
            b.box('blue',((i-.5)*.816,-.113,(j-1)*.967),(.786,.034,.937))
    b.box('steel',(0,.148,0),(.144,.193,2.862))
    b.box('steel',(0,.17,0),(1.793,.223,.144))
    b.box('grey',(sign*.824,.058,0),(.164,.37,.376))
    for z in [-1.314,1.314]:
        b.box('grey',(sign*.837,.041,z),(.188,.248,.202))
    b.finish(repeat=(4,(sign*length,0,0)))
    b=_Batch(f,'09 • photovoltaic bridle '+str(sign),anchor,rot)
    b.tube('ink',(0,0,0),(sign*7.685,.209,0),.098,7)
    b.box('grey',(sign*.427,.056,0),(.466,.514,.623))
    for v in [-1,1]:
        b.tube('nickel',(sign*.473,.12,0),(sign*2.296,.227,v*1.274),.042,6)
        b.tube('steel',(sign*.504,.15,v*1.316),(sign*7.5,.1,v*1.316),.044,6)
    b.box('amber',(sign*7.619,.144,.021),(.141,.172,.163))
    b.finish()


def _telemetry(f):
    b=_Batch(f,'10 • command head')
    b.box('grey',(.522,-.42,10.463),(1.193,1.216,.783))
    b.box('hull',(.46,-.42,10.944),(1.527,1.288,.624))
    b.box('ink',(.531,-1.064,10.91),(1.386,.227,.538))
    b.box('orange',(.515,-.287,11.275),(1.28,1.12,.168))
    b.box('steel',(-.62,.13,10.452),(.871,.951,.589))
    b.finish(bevel=.047)
    b=_Batch(f,'11 • navigation optics and aerial')
    for j in [-1,1]:
        x=.534+j*.274
        b.tube('steel',(x,-1.09,10.891),(x,-1.274,10.891),.197,10)
        b.tube('visor',(x,-1.254,10.891),(x,-1.321,10.891),.157,10)
        b.box('aqua',(x,-1.357,10.964),(.119,.076,.043))
    b.drum('steel',(.928,-.071,11.281),1.49,.118,8,.092)
    b.drum('nickel',(.928,-.071,12.661),1.128,.071,7,.039)
    b.drum('alert',(.928,-.071,13.712),.157,.104,8)
    b.box('grey',(.925,-.071,12.209),(.537,.159,.213))
    b.tube('steel',(-.71,.14,10.514),(-1.107,.469,11.612),.178,8)
    b.tube('grey',(-1.191,.479,11.541),(-1.192,.024,11.906),.19,8)
    b.drum('grey',(-1.079,.459,11.46),.316,.279,10)
    b.finish()
    # A shallow faceted ceramic reflector on an offset gimbal.
    direction=Vector((-.23,-.87,.439)).normalized()
    R=direction.to_track_quat('Z','Y').to_matrix()
    b=_Batch(f,'12 • return dish',(-1.216,.129,11.937),R)
    rings=[]
    for r,z in [(.222,-.11),(.724,.018),(1.111,.286)]:
        rings.append([b.bm.verts.new(_radial(i*pi/10,r,z)) for i in range(20)])
    b.face('hull',rings[0])
    for j in (1,2):
        for i in range(20):
            b.face('hull' if i%5 else 'frost',[rings[j-1][i-1],rings[j][i-1],rings[j][i],rings[j-1][i]])
    dish=b.finish()
    solid=dish.modifiers.new('Ceramic thickness','SOLIDIFY')
    solid.thickness=.07;solid.offset=-1.;solid.use_rim=True
    b=_Batch(f,'13 • return feed',(-1.216,.129,11.937),R)
    for i in range(3):
        angle=2*pi*i/3
        b.tube('steel',_radial(angle,1.018,.207),_radial(angle,.091,.762),.033,6)
    b.drum('ink',(0,0,.671),.212,.134,8)
    b.drum('gold',(0,0,.827),.13,.102,8)
    b.finish()


def _umbilical(f):
    """The shore-power connection is on the shaded service side of the hull."""
    deck=(-7.57,-2.14,0.)
    b=_Batch(f,'14 • ground power skid',deck)
    b.pod((0,0,0),[
        (.0,2.82,1.762,.178,'seal'),(.184,2.83,1.777,.152,'steel'),
        (.261,2.77,1.726,.167,'grey'),(.447,2.519,1.581,.13,'ink'),
        (1.673,2.477,1.547,.128,'hull'),(1.808,2.591,1.657,.136,'grey'),
        (1.926,2.519,1.516,.179,'frost')])
    b.box('ink',(-.321,-.774,1.003),(1.475,.149,1.027))
    for j in range(5):
        b.box('grey',(-.316,-.859,.656+.181*j),(1.328,.136,.093))
    b.box('teal',(.742,-.787,1.088),(.553,.129,.854))
    b.box('ice',(.742,-.866,1.288),(.412,.061,.074))
    for i in [-1,1]:
        b.box('steel',(1.261*i,.06,1.147),(.218,1.022,1.526))
        b.box('orange',(1.285*i,.062,1.247),(.281,1.03,.31))
        b.sweep('nickel',[(1.101*i,-.627,1.853),(1.101*i,-.626,2.142),
                  (1.101*i,.647,2.142),(1.101*i,.647,1.851)],.054,6)
        b.drum('grey',(1.126*i,.511,1.902),.318,.181,8)
        b.drum('amber',(1.126*i,.511,2.204),.202,.13,8)
        for j in [-1,1]:
            b.box('steel',(1.362*i,.528*j,.122),(.451,.309,.212))
            b.drum('nickel',(1.48*i,.528*j,.196),.121,.084,6)
    b.box('ink',(-.341,.086,1.937),(.874,1.059,.242))
    b.box('blue',(-.341,.087,2.077),(.79,.944,.067))
    for i in [-1,1]:
        b.tube('grey',(.652,.341*i,1.481),(.652,.341*i,2.949),.158,8)
        b.tube('nickel',(.652,.341*i,2.905),(.652,.341*i,3.67),.098,8)
        b.tube('ochre',(.652,.341*i,2.711),(.652,.341*i,2.936),.201,8)
        b.beam('steel',(-.298,.492*i,1.934),(.652,.341*i,2.79),.096,.129)
    b.box('grey',(.667,0,3.644),(.511,1.046,.364))
    b.box('ink',(.759,0,3.763),(.467,.995,.374))
    b.box('lamp',(.632,-.525,3.719),(.229,.076,.119))
    b.finish()
    b=_Batch(f,'15 • dual shore leads')
    for i,m in [(-1,'ochre'),(1,'seal')]:
        # Long, broad sag, tangent into the vertical socket at the lower side.
        line=[(-6.833,-2.14+.267*i,3.711),(-6.522,-2.133+.265*i,3.832),
              (-6.102,-2.066+.251*i,3.864),(-5.638,-1.981+.247*i,3.779),
              (-5.297,-1.852+.24*i,3.745),(-4.938,-1.693+.241*i,3.877),
              (-4.718,-1.527+.233*i,4.189),(-4.537,-1.391+.233*i,4.731),
              (-4.434,-1.312+.231*i,5.52),(-4.371,-1.241+.226*i,5.945),
              (-4.206,-1.131+.229*i,6.244),(-3.96,-1.081+.229*i,6.439),
              (-3.658,-1.056+.232*i,6.472)]
        b.sweep(m,line,.091,7)
        b.tube('steel',line[-2],line[-1],.154,8)
        b.tube('ink',line[0],line[1],.142,8)
        b.tube('nickel',line[7],line[8],.108,8)
        b.tube('grey',(-3.776,-1.056+.232*i,6.472),(-3.402,-1.056+.232*i,6.472),.203,8)
    b.box('carbon',(-3.534,-1.056,6.473),(.238,.964,.622))
    b.box('grey',(-3.588,-1.061,6.904),(.164,.959,.193))
    b.box('aqua',(-3.691,-1.061,6.899),(.081,.769,.084))
    for x,y,z in [(-5.649,-1.976,3.797),(-4.448,-1.319,5.412)]:
        b.box('steel',(x,y,z),(.267,.74,.23))
    b.finish()


def model(ctx):
    """Build only editable native objects under ctx.root. No physics or sound."""
    f=_Frame(ctx)
    _apron(f)
    for i in range(4):_gear(f,i)
    _hull(f)
    for side in (-1,1):_cargo(f,side)
    _freight(f)
    for side in (-1,1):_wing(f,side)
    _telemetry(f)
    _umbilical(f)
