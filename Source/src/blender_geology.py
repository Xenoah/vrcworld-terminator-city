"""Crater 07 • native Blender 4.3 breccia outcrops for the south transect.

Call model(ctx) after meshing the regolith. ctx provides collection, root, mat
and ground(x,z). Survey coordinates use horizontal X,Z and vertical Y. Blender
coordinates use X,-Z,Y. All lengths are in metres. Shading controls remain live on the matrix blocks.
"""
from math import cos, sin, radians, pi
from random import Random

import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

MATERIALS = ('regolith','dust','basalt','stone')
# Each block was laid out against the surveyed impact lip and grade.
# Label, survey x,z, span, breadth, thickness, strike, dip, roll, matrix,
# fracture normal and intercept in local rock space, fixed shape seed.
BLOCKS = (
    ('E01 Keel',   5.34,59.54, 2.41,1.63,1.61, -10, -9, 11, 'dust',     (1,.24,-.26,-.12), 211),
    ('E02 Shelf',  2.98,59.49, 1.52,1.42, .73,  20,  9, -6, 'stone',    None,             234),
    ('E03 Scarp',  7.48,59.03, 1.83,1.28,1.19,  11,-14, 13, 'basalt',   (1,-.37,.43,.18), 335),
    ('E04 Flake',  6.04,57.64, 1.49, .99, .63, -21, -7, 18, 'regolith', None,             321),
    ('E05 Talus',  2.97,57.43, 1.12, .81, .48,  24,  9,-14, 'dust',     None,             223),
    ('E06 Crown',  7.59,61.14, 1.87,1.38,1.36,  -9, 16,-12, 'stone',    (1,.12,.17,.28),  502),
    ('E07 Ledge',  5.32,61.37, 1.68, .96, .82, -28, 15,  7, 'regolith', None,             431),
    ('W01 Slab', -14.81,57.04, 1.81,1.44, .81,  18,  4,  9, 'dust',     None,             918),
    ('W02 Core', -13.46,58.91, 2.33,1.41,1.54, -12, 12,-17, 'regolith', (1,.18,.27,.26),  887),
    ('W03 Spall',-11.63,57.71, 1.22,1.02, .87,  32, -8, 11, 'basalt',   None,             567),
)

# Roughly parallel tabular partings, then asymmetric conchoidal damage at
# the ends. The plane normals are deliberately not unit length. Intercepts
# refer to their dot product with the local coordinates of a nominal 2 m box.
PLANES = (
    (1., .14,-.19,.94), (-1.,-.11, .16,.97),
    (.19,1., .16,1.00), (-.07,-1.,-.09,.95),
    (.17,-.19,1.,.98), (-.22,.13,-1.,.98),
    (1., .73,.37,1.25), (.72,-1., .1,1.24),
    (-1., .74,-.18,1.29),(-.62,-1.,-.17,1.12),
    (-.78, .47,1.,1.32),(.48,.69,1.,1.39),
    (.91,-.33,1.,1.38), (-.26,-.85,.97,1.29),
    (-.08,.98,-.76,1.37),(.62,-.39,-.98,1.18),
    (-1.,-.19,-.87,1.44),
)


def _cut(bm, normal, offset):
    """Keep one side of a real plane cut and close the broken face."""
    n = Vector(normal)
    centre = n * (offset / n.length_squared)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:],
                           plane_co=centre, plane_no=n.normalized(),
                           dist=.000001, clear_outer=True)
    border = [e for e in bm.edges if e.is_boundary]
    if border:
        bmesh.ops.holes_fill(bm, edges=border, sides=0)
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])


def _blank(seed):
    r = Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm,size=2.62)
    for i,p in enumerate(PLANES):
        wobble = .105 if i<6 else .167
        n = [component+r.uniform(-wobble,wobble) for component in p[:3]]
        _cut(bm,n,p[3]+r.uniform(-.098,.081))
    bmesh.ops.dissolve_degenerate(bm,dist=.03,edges=bm.edges[:])
    return bm


def _parting(bm,seed):
    """Interrupt an exposed flank with inclined, tapering fracture grooves."""
    r = Random(seed+405)
    grade = Vector((r.uniform(-.35,.35),r.uniform(-.2,.2),1.)).normalized()
    # A pair of neighbouring inclined fractures. The narrower one feathers
    # out before reaching the opposite, buried side of the rock.
    for offset,gap in ((.061,.072),(.43,.042)):
        for edge in (offset-gap,offset+gap,offset):
            bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],
                                   plane_co=grade*edge,plane_no=grade,dist=.006)
        for v in bm.verts:
            p = v.co
            if abs(p.dot(grade)-offset)<.00005:
                taper = max(0.,min(1.,.58+.48*p.y+.31*cos(3.*p.x+seed)))
                if offset>.2:
                    taper *= max(0.,min(1.,.62+1.5*p.x))
                v.co -= gap*taper*(p-grade*p.dot(grade))


def _shape(bm,scale,angles,seed):
    # Subdivide individual fracture faces into a finer triangular lattice.
    # Their original inclination
    # remains legible even where shallow irregular chipping crosses a seam.
    bmesh.ops.dissolve_degenerate(bm,dist=.024,edges=bm.edges[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=2,use_grid_fill=True)
    if scale[2]>.96:
        _parting(bm,seed)
        bmesh.ops.triangulate(bm,faces=bm.faces[:])
    bm.normal_update()
    for v in bm.verts:
        x,y,z = v.co
        a = sin(4.7*x-2.15*y+.17*seed+1.83*z)
        b = cos(8.7*y-5.1*x+2.23*z-.31*seed)
        c = sin(14.3*z+9.7*y+1.12*seed)
        strength = min(1.,4.1*min(edge.calc_length() for edge in v.link_edges))
        v.co += v.normal*(.047*a+.041*b+.024*c)*strength
    transform = Euler(tuple(map(radians,angles)),'XYZ').to_matrix()
    transform = transform @ Matrix.Diagonal(Vector(scale)*.5)
    bmesh.ops.transform(bm, matrix=transform.to_4x4(), verts=bm.verts[:])
    bm.normal_update()
    for face in bm.faces:
        face.smooth = True
    for edge in bm.edges:
        edge.smooth = edge.calc_face_angle(0.) < radians(32.)


def _uv(bm,origin):
    """Map real distances in the dominant fracture plane."""
    layer = bm.loops.layers.uv.new('Rock UV')
    for face in bm.faces:
        axis = max(range(3),key=lambda i:abs(face.normal[i]))
        a,b = ((1,2),(0,2),(0,1))[axis]
        for loop in face.loops:
            p = loop.vert.co+origin
            loop[layer].uv = (p[a]*.87,p[b]*.87)


def _object(ctx,bm,label,origin,weighted=False):
    bm.normal_update()
    _uv(bm,origin)
    mesh = bpy.data.meshes.new('Breccia '+label)
    for name in MATERIALS:
        mesh.materials.append(ctx.mat(name))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(label,mesh)
    ctx.collection.objects.link(obj)
    obj.parent = ctx.root
    obj.location = origin
    if weighted:
        mod = obj.modifiers.new("Face weighted highlights",'WEIGHTED_NORMAL')
        mod.keep_sharp = True
        mod.weight = 33
    return obj


def _embedded(dst,bm,seed,base,amount):
    """Angular light and dark lithic clasts, with their bases sunk into a face."""
    rng = Random(seed+219)
    candidates = []
    for f in bm.faces:
        if f.normal.z<-.20 or len(f.verts)!=3:
            continue
        a,b,c = [v.co for v in f.verts]
        centre = (a+b+c)/3
        clearance = min((p-centre).cross(q-p).length/(q-p).length
                        for p,q in ((a,b),(b,c),(c,a)))
        if clearance<.011:
            continue
        # Favour the surfaces exposed to an observer inside the rope.
        score = clearance*rng.uniform(.35,1.)*(1.+.6*f.normal.y)
        candidates.append((score,centre,clearance,f.normal.copy()))
    for score,centre,clearance,n in sorted(candidates,key=lambda t:-t[0])[:amount]:
        u = n.orthogonal().normalized()
        v = n.cross(u)
        r = min(.084,clearance*.90)
        turn = rng.random()*pi
        u = u*cos(turn)+v*sin(turn)
        v = n.cross(u)*rng.uniform(.41,.88)
        sides = rng.choice((4,5,6))
        rim = []
        for j in range(sides):
            a = (j+rng.uniform(-.24,.24))*2*pi/sides
            direction = cos(a)*u+sin(a)*v
            rim.append(dst.verts.new(centre+r*(direction*rng.uniform(.71,1.)-.047*n)))
        top = dst.verts.new(centre+r*(.128*n+u*.145))
        material = 3 if base=='basalt' or (base!='stone' and rng.random()<.57) else 2
        for j in range(sides):
            dst.faces.new((rim[j-1],rim[j],top)).material_index = material
        dst.faces.new(rim[::-1]).material_index = material


def model(ctx):
    """Make linked, editable rock meshes. Modifiers remain live in the blend."""
    result = []
    for label,x,z,l,w,h,strike,dip,roll,base,fracture,seed in BLOCKS:
        template = _blank(seed)
        for side in ((-1,1) if fracture else (0,)):
            bm = template.copy()
            section = label
            if side:
                section += ' A' if side<0 else ' B'
                # Both pieces are cut from the very same physical parent block.
                _cut(bm,Vector(fracture[:3])*(-side), -side*fracture[3]-.021)
            _shape(bm,(l,w,h),(dip,roll,strike),seed)
            centre = Vector((x,-z,ctx.ground(x,z)))
            centre.z += .17*h
            if side:
                # Open the joint in the direction normal to its actual sloping face.
                n = Vector((fracture[0]/l,fracture[1]/w,fracture[2]/h))
                n.rotate(Euler(tuple(map(radians,(dip,roll,strike))),'XYZ'))
                centre += n.normalized()*(.047*side)
            for f in bm.faces:
                f.material_index = MATERIALS.index(base)
            inclusions = bmesh.new()
            _embedded(inclusions,bm,seed+side,base,int(7+l*5))
            rock = _object(ctx,bm,section,centre,weighted=True)
            rock["Outcrop"] = label
            rock["Survey position XZ"] = [x,z]
            rock["Matrix"] = base
            result.append(rock)
            if inclusions.verts:
                child = _object(ctx,inclusions,section+' • clasts',centre)
                child.parent = rock
                child.location = (0.,0.,0.)
                result.append(child)
            else:
                inclusions.free()
        template.free()
    return result

