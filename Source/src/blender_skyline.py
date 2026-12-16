"""East Tranquility / Fold 12. Native Blender model, metres, Z up.

A two-temperature radiator on a stepped heat-recovery mast. The two banks
use different chord profiles, root elevations and pitch. Each editable source
bay owns its array, so changing repeat count does not regenerate the mesh.
"""
from math import radians, cos, sin, pi
import bpy
import bmesh
from mathutils import Vector, Matrix

# Station X and Z. The object basis is a right-handed rotation in Blender.
SITE = (-82.0, -132.5)
AZIMUTH = radians(18.0)


class _Part:
    """One multi-material BMesh per independently editable subassembly."""

    def __init__(self,ctx,title,elevation=0.):
        self.ctx=ctx
        self.title='Fold 12 | '+title
        self.bm=bmesh.new()
        self.slots={}
        self.elevation=elevation

    def index(self,mat):
        if mat not in self.slots:
            self.slots[mat]=len(self.slots)
        return self.slots[mat]

    def skin(self,verts,mat):
        slot=self.index(mat)
        for v in verts:
            for f in v.link_faces:
                f.material_index=slot

    def face(self,mat,*vertices):
        f=self.bm.faces.new(vertices)
        f.material_index=self.index(mat)
        return f

    def box(self,mat,p,xyz,rotation=None):
        scale=Matrix.Diagonal(Vector((*xyz,1.0)))
        if rotation is not None:
            scale=rotation.to_4x4()@scale
        matrix=Matrix.Translation(Vector(p))@scale
        result=bmesh.ops.create_cube(self.bm,size=1.,matrix=matrix)
        self.skin(result['verts'],mat)

    def spar(self,mat,a,b,width,depth=None):
        a,b=Vector(a),Vector(b)
        axis=b-a
        R=axis.to_track_quat('Z','Y').to_matrix()
        self.box(mat,(a+b)*.5,(width,depth or width,axis.length),R)

    def cone(self,mat,a,b,r,r2=None,n=10):
        a,b=Vector(a),Vector(b)
        axis=b-a
        R=axis.to_track_quat('Z','Y').to_matrix().to_4x4()
        T=Matrix.Translation((a+b)*.5)@R
        res=bmesh.ops.create_cone(self.bm,cap_ends=True,cap_tris=False,segments=n,
           radius1=r,radius2=r if r2 is None else r2,depth=axis.length,matrix=T)
        self.skin(res['verts'],mat)

    def drum(self,mat,z,h,r,r2=None,n=14):
        self.cone(mat,(0,0,z),(0,0,z+h),r,r2,n)

    def duct(self,mat,pts,r,sides=7):
        """Mitered polygonal thermal line, with shared vertices at bends."""
        points=[Vector(p) for p in pts]
        directions=[(b-a).normalized() for a,b in zip(points,points[1:])]
        u=directions[0].orthogonal().normalized()
        first=prev=None
        for i,p in enumerate(points):
            a=directions[max(0,i-1)]
            b=directions[min(len(directions)-1,i)]
            n=(a+b).normalized()
            v=a.cross(u).normalized()
            ring=[]
            for j in range(sides):
                theta=2*pi*j/sides
                radial=r*(u*cos(theta)+v*sin(theta))
                ring.append(self.bm.verts.new(p+radial-a*(radial.dot(n)/a.dot(n))))
            if i:
                for j in range(sides):
                    self.face(mat,prev[j-1],prev[j],ring[j],ring[j-1])
            else:
                first=ring
            prev=ring
            u=a.rotation_difference(b)@u
        self.face(mat,*first[::-1])
        self.face(mat,*prev)

    def finish(self,bevel=None,sheet=None,repeat=None):
        mesh=bpy.data.meshes.new(self.title)
        self.bm.normal_update()
        self.bm.to_mesh(mesh)
        self.bm.free()
        for key in self.slots:
            mesh.materials.append(self.ctx.mat(key))
        mesh.update()
        obj=bpy.data.objects.new(self.title,mesh)
        self.ctx.collection.objects.link(obj)
        obj.parent=self.ctx.root
        obj.location=(SITE[0],-SITE[1],self.elevation)
        obj.rotation_euler.z=AZIMUTH
        obj['assembly']='Heat recovery / Fold 12'
        if sheet:
            mod=obj.modifiers.new('Radiator sheet gauge','SOLIDIFY')
            mod.thickness=sheet
            mod.offset=-1.
            mod.use_rim=True
            mod.use_even_offset=True
        if bevel:
            mod=obj.modifiers.new('Chamfered edges','BEVEL')
            mod.width=bevel
            mod.segments=1
            mod.limit_method='ANGLE'
            mod.angle_limit=radians(35.)
            mod.use_clamp_overlap=True
            mod.harden_normals=True
        if repeat:
            count,dz=repeat
            mod=obj.modifiers.new('Repeat by service pitch','ARRAY')
            mod.count=count
            mod.use_relative_offset=False
            mod.use_constant_offset=True
            mod.constant_offset_displace=(0.,0.,dz)
            mod.use_merge_vertices=False
            obj['pitch_m']=dz
        return obj


def _foundation(ctx):
    # Survey each bearing. The common table stays perfectly level.
    def ground(p):
        u,v=p
        x=SITE[0]+u*cos(AZIMUTH)-v*sin(AZIMUTH)
        z=SITE[1]-u*sin(AZIMUTH)-v*cos(AZIMUTH)
        return float(ctx.ground(x,z))
    p=_Part(ctx,'01 / six bearing shoes')
    p.drum('basalt',ground((0.,0.))-2.1,3.75,5.28,4.84,12)
    p.drum('steel',-.81,1.24,5.39,5.08,12)
    p.drum('carbon',.21,2.53,4.77,4.41,12)
    p.drum('hull',2.61,.89,4.74,4.14,12)
    for i in range(6):
        a=radians(30.+i*60.)
        u=6.46*cos(a);v=6.46*sin(a)
        y=ground((u,v))
        p.cone('basalt',(u,v,y-1.72),(u,v,.37),1.47,1.28,8)
        p.cone('steel',(u,v,.22),(u,v,.76),1.09,1.,8)
        p.cone('orange',(u,v,.74),(u,v,1.02),.91,n=8)
        p.spar('grey',(u,v,.87),(.47*u,.47*v,13.16),1.13,.91)
        p.cone('nickel',(u,v,.87),(.61*u,.61*v,12.58),.19,n=6)
        p.spar('steel',(.98*u,.98*v,1.1),(.36*u,.36*v,2.34),.55,.59)
    p.finish()
    p=_Part(ctx,'02 / pump housing')
    p.drum('grey',3.44,9.48,3.61,3.18,14)
    p.drum('ink',12.82,2.46,3.49,4.19,14)
    p.drum('grey',15.19,1.03,4.29,4.37,14)
    p.drum('teal',16.14,2.39,4.36,4.01,14)
    p.drum('nickel',18.43,.34,4.11,n=14)
    p.drum('carbon',18.72,1.55,3.66,3.48,14)
    p.drum('hull',20.23,1.28,3.77,2.99,14)
    for j in range(8):
        a=pi*j*.25
        p.spar('steel',(3.71*cos(a),3.71*sin(a),12.88),
          (3.86*cos(a),3.86*sin(a),20.42),.32,.46)
        p.box('warm',(3.63*cos(a),3.63*sin(a),19.47),(.46,.46,.31))
    p.finish()


def _spindle(ctx):
    p=_Part(ctx,'03 / tapered condenser')
    p.drum('ink',20.98,10.6,3.14,2.54,12)
    p.drum('steel',30.97,26.19,2.61,1.97,12)
    p.drum('grey',56.76,7.07,2.13,1.81,12)
    p.drum('ink',63.62,1.91,1.93,1.41,12)
    p.drum('gold',65.46,.67,1.44,1.28,12)
    p.drum('frost',66.09,1.14,1.32,.78,12)
    p.finish()
    p=_Part(ctx,'04 / lattice segment',21.08)
    for a in range(4):
        angle=radians(45+a*90)
        def foot(t,h):
            return (3.83*cos(t),3.83*sin(t),h)
        p.spar('hull',foot(angle,-.06),foot(angle,5.87),.51,.53)
        p.spar('grey',foot(angle,0),foot(angle+pi/2,0),.35,.37)
        p.spar('steel',foot(angle,.07),foot(angle+pi/2,5.77),.32,.35)
        p.spar('nickel',foot(angle+pi/2,.07),foot(angle,5.77),.17,.17)
        p.box('ink',foot(angle,.15),(.84,.84,.74))
        if a==2:
            p.box('ochre',(-2.81,-2.87,.18),(.82,.88,.42))
    p.finish(repeat=(7,5.81))
    p=_Part(ctx,'05 / distribution backbone')
    # Off-centre insulated supply and two bare return pipes. The change in
    # cross-section continues up through the narrow end of the service tower.
    for j,(x,y,r,mat) in enumerate([(-1.52,-3.22,.49,'gold'),(.01,-3.23,.34,'nickel'),(.87,-3.25,.29,'steel')]):
        h=59.3+2.43*j
        p.duct(mat,[(x,-3.68,5.4),(x,-4.61,7.31),(x,-4.61,18.43),
           (x,-4.22,20.74),(x,y,22.28),(x,y,h),
           (x,-2.74,h+.61),(x,-1.74,h+.94),(x,-.57,h+.94)],r,9)
        for k in range(6):
            z=25.2+5.81*k
            p.cone('ink',(x,y,z),(x,y,z+.34),r+.14,n=8)
    for k in range(7):
        z=25.31+5.81*k
        p.box('grey',(-.27,-3.18,z),(4.69,1.12,.21))
        p.box('ice' if k%2==0 else 'warm',(-.27,-3.82,z),(1.47,.17,.142))
    p.finish()
    p=_Part(ctx,'06 / channeled cladding',22.91)
    for j in range(4):
        p.box('hull' if j!=2 else 'teal',(1.66+j*.291,-3.03,1.88),(.229,.42,4.91))
    p.box('carbon',(2.06,-2.82,1.91),(1.39,.32,5.36))
    p.box('ochre',(2.06,-3.11,4.47),(1.36,.35,.32))
    p.finish(repeat=(7,5.81))


def _pleat(ctx,east):
    sign=1 if east else -1
    title='08 / low bank' if east else '07 / high bank'
    origin=32.14 if east else 31.18
    array=(5,4.28) if east else (8,4.27)
    # Stations along one folded leaf. Pressure-side surfaces are faceted.
    # The high bank curves up into a flared tip. The return bank turns down.
    sections=([(2.58,.75,2.69),(4.53,.79,3.12),(8.11,.36,3.61),
               (11.59,-.94,2.48),(13.67,-1.72,1.27)] if east else
              [(2.43,-.11,2.73),(4.88,.64,3.19),(9.06,2.33,3.62),
               (13.33,5.86,2.91),(15.09,7.98,1.36)])
    p=_Part(ctx,title+' / pleated skin',origin)
    grid=[]
    for i,(x,z,d) in enumerate(sections):
        # Folded V channels are mirrored in plan but have different pitches.
        pleat=[]
        for j,(v,h) in enumerate([(-1.,-1.07),(-1.,.31),(-.61,.97),(-.25,.27),(.16,1.11),(.62,.34),(1.,.83)]):
            bump=.19 if j%2 and i%2 else 0.
            pleat.append(p.bm.verts.new((x*sign,v*d,z+h+bump)))
        grid.append(pleat)
    for i in range(4):
        for j,mat in enumerate(['hull','frost','visor','blue','steel','grey']):
            q=[grid[i][j],grid[i+1][j],grid[i+1][j+1],grid[i][j+1]]
            if sign<0:q.reverse()
            # Alternating diagonals give each pleat a crisp change of normal.
            if (i+j)%2:q=q[1:]+q[:1]
            p.face(mat,q[0],q[1],q[2])
            p.face('hull' if j==1 and i%2 else mat,q[0],q[2],q[3])
    p.finish(sheet=.137,repeat=array)
    p=_Part(ctx,title+' / capillaries',origin)
    lower=[(x*sign,-d-.05,z-1.11) for x,z,d in sections]
    p.duct('steel',lower,.158,6)
    p.duct('nickel',[(x*sign,-d-.143,z-.78) for x,z,d in sections],.086,6)
    p.duct('grey',[(x*sign,d,z+.79) for x,z,d in sections],.194,6)
    for i,(x,z,d) in enumerate(sections):
        p.spar('ink',(x*sign,-d,z-.37),(x*sign,d,z+.6),.226,.33)
        if i in (1,3):
            p.box('steel',(x*sign,-d,z-.391),(.39,.48,1.73))
            p.box('hull',(x*sign,-d-.24,z-.318),(.316,.26,1.29))
    x,z,d=sections[-1]
    p.spar('orange' if east else 'ochre',(x*sign,-d,z-.94),(x*sign,d,z+.83),.551,.614)
    p.box('aqua' if east else 'amber',(x*sign,-d-.21,z-.74),(.33,.34,.231))
    p.finish(repeat=array)
    p=_Part(ctx,title+' / insulated branch',origin)
    # Insulating shrouds stop at the fold line, leaving the outboard third
    # uncovered. The two banks have different support spacing and edge trims.
    for i in [0,1]:
        x,z,d=sections[i]
        x2,z2,d2=sections[i+1]
        p.spar('teal' if east else 'steel',(x*sign,-d+.492,z-.92),
          (x2*sign,-d2+.492,z2-.92),1.18,1.23)
        p.spar('ochre' if east else 'gold',(x*sign,-d-.203,z-1.18),
          (x2*sign,-d2-.203,z2-1.18),.22,.23)
    x,z,d=sections[2]
    p.box('grey',(x*sign,-d,z-.42),(.47,.64,2.03))
    p.box('carbon',(x*sign,-d-.24,z-.41),(.62,.48,.98))
    p.box('teal' if east else 'ochre',(x*sign,-d-.42,z-.43),(.46,.29,.49))
    x,z,d=sections[3]
    p.spar('hull',(x*sign,-d-.02,z-.27),(x*sign,d,z+.81),.313,.49)
    p.finish(repeat=array)
    p=_Part(ctx,title+' / stays',origin)
    # Each truss terminates at the next leaf, leaving the last leaf free.
    for i in [1,2,3]:
        x,z,d=sections[i]
        x2,z2,d2=sections[i+1]
        p.spar('grey',(x*sign,-d+.11,z+.18),(x2*sign,-d2+.11,z2+array[1]-.71),.267,.274)
        p.spar('steel',(x2*sign,d2-.08,z2+.61),(x*sign,d-.08,z+array[1]+.39),.226,.217)
    x,z,d=sections[2]
    p.cone('nickel',(x*sign,-d,z),(x*sign,-d,z+array[1]-.48),.126,n=6)
    x,z,d=sections[1]
    p.box('steel',(x*sign,-1.74,z+1.66),(.65,1.49,3.79))
    p.box('hull',(x*sign,-2.49,z+1.64),(.48,.31,3.54))
    p.box('ink',(x*sign,-2.68,z+1.64),(.351,.163,1.41))
    p.box('aqua' if east else 'ice',(x*sign,-2.77,z+1.64),(.135,.077,.85))
    p.finish(repeat=(array[0]-1,array[1]))


def _head(ctx):
    # The offset, weather-shielded hot-loop manifold is intentionally
    # asymmetric. Short squared stacks indicate the two return circuits.
    p=_Part(ctx,'09 / hot loop shield')
    p.box('grey',(1.7,1.31,55.57),(3.11,3.07,20.52))
    p.box('hull',(2.61,1.71,64.95),(2.96,3.32,6.67))
    p.box('teal',(2.26,-.69,64.16),(1.74,2.46,5.42))
    p.box('hull',(1.48,-1.48,64.58),(.91,1.67,6.38))
    p.box('steel',(2.68,1.68,68.53),(3.2,3.34,.82))
    p.box('orange',(2.91,1.43,69.09),(2.84,3.18,.52))
    p.box('grey',(-.69,1.61,65.76),(2.54,2.11,4.29))
    p.finish(bevel=.19)
    p=_Part(ctx,'10 / secondary fins',51.65)
    p.box('ink',(3.91,1.25,.57),(2.63,3.36,.58))
    p.spar('hull',(3.11,-.41,.38),(7.21,-.18,2.42),.48,.47)
    p.spar('frost',(3.19,2.64,.42),(7.21,2.52,2.42),.48,.47)
    p.spar('nickel',(7.04,-.22,2.44),(7.04,2.54,2.44),.25,.38)
    p.box('blue',(5.43,1.1,1.53),(4.18,2.72,.29),Matrix.Rotation(-.457,3,'Y'))
    p.finish(repeat=(5,2.76))
    p=_Part(ctx,'11 / loop returns')
    for i in range(3):
        x=1.73+.89*i
        h=71.41+1.62*i
        p.duct('nickel' if i!=1 else 'gold',[(x,-1.24,66.19),(x,-1.24,h-.61),
              (x,-.59,h),(x,1.91,h),(x,2.49,h-.71),(x,2.49,68.8)],.24,8)
        p.box('ink',(x,-1.27,69.28),(.74,.76,.33))
    p.box('steel',(2.59,-.92,68.76),(3.47,1.14,.51))
    for i in range(3):
        p.box('ice',(2.37,-1.971,63.15+i*.74),(1.07,.24,.179))
    p.box('alert',(3.52,.62,74.91),(.41,.44,.33))
    p.finish()


def model(ctx):
    """Build the non-animated installation directly in the open .blend."""
    _foundation(ctx)
    _spindle(ctx)
    _pleat(ctx,False)
    _pleat(ctx,True)
    _head(ctx)
