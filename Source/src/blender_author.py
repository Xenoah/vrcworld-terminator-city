"""Native Blender authoring. Run with Blender 4.3.2, never imports the game buffers.
Builds the metre-scale mechanisms, shells, regolith and fittings in their native hierarchy.
Each procedural recipe is executed here. Shell bevels and swept pipe profiles stay live.
"""
import os,sys,time,json,math,importlib,argparse
from pathlib import Path
from collections import defaultdict,Counter
from functools import lru_cache
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import bpy,bmesh
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
import numpy as np
from fabricate import Part,rot,unit,basis,circ
from surfaces import mat,P,sky
ROOT=HERE.parent
WORK=ROOT/'working'
SCENE=bpy.context.scene
FPS=30
CHANGE=Matrix.Rotation(math.pi/2,4,'X')
MODULES=['terrain','colony','communications','rover','station','quarters','freight','viaduct','transect','earth','armour']
TITLES=['Mare / 100 impacts','Horizon District','DS-04 | Relay','Kestrel | Maintenance','Observatory | T1 + E2','HAB 03 | Living quarters','E2 | Sample transfer','EVA | East viaduct','EVA | South transect','Earth | Planetary disc','Whipple | Service jackets']
COUNTS=Counter();GEO=None
def vec(p):return Vector(tuple(float(x) for x in p))
def matrix(p,R):return Matrix.Translation(vec(p))@Matrix(np.asarray(R,float).tolist()).to_4x4()
def lin(hexcolor):
    q=np.array(list(bytes.fromhex(hexcolor.lstrip('#'))))/255
    return np.where(q<=.04045,q/12.92,((q+.055)/1.055)**2.4).tolist()
@lru_cache(32)
def picture(key):
    image=bpy.data.images.load(str(WORK/'maps'/(key+'.png')),check_existing=True)
    image.pack()
    return image
@lru_cache(256)
def material(key):
    desc=mat(key)
    m=bpy.data.materials.new('TC / '+desc['id'])
    m['tc_mat']=json.dumps(key)
    m.use_nodes=True;m.metallic=desc['metal'];m.roughness=desc['rough']
    col=lin(desc['color'])+[1.]
    m.diffuse_color=col
    nodes=m.node_tree.nodes;L=m.node_tree.links;nodes.clear()
    def new(typ,x,y=0):
        o=nodes.new('ShaderNode'+typ);o.location=(x,y);return o
    out=new('OutputMaterial',840,80);p=new('BsdfPrincipled',210,60)
    p.inputs['Roughness'].default_value=desc['rough']
    p.inputs['Metallic'].default_value=desc['metal']
    tint=new('RGB',-640,290);tint.label='Albedo tint';tint.name='TC_Tint';tint.outputs[0].default_value=col
    base=tint.outputs[0]
    texture=desc['tex']
    if texture:
        tex=new('TexImage',-670,-40);tex.image=picture(texture)
        mix=new('MixRGB',-209,240);mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1.
        L.new(base,mix.inputs[1]);L.new(tex.outputs['Color'],mix.inputs[2]);base=mix.outputs[0]
        strength={'weave':.09,'calf':.095,'fines':.18,'alloy':.025,'grating':.31,'gold':.29,'wood':.097,'deck':.12}.get(texture,0)
        if strength:
            normal=new('Bump',-187,-91)
            normal.inputs['Distance'].default_value=.012
            normal.inputs['Strength'].default_value=strength
            L.new(tex.outputs['Color'],normal.inputs['Height']);L.new(normal.outputs[0],p.inputs['Normal'])
        if texture=='glyph':
            L.new(tex.outputs['Alpha'],p.inputs['Alpha'])
            m.surface_render_method='DITHERED'
    L.new(base,p.inputs['Base Color'])
    if desc['emission']:
        L.new(base,p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=desc['emission']*1.7
    source=p.outputs[0]
    if desc['id']=='glass':
        m.diffuse_color=col[:3]+[.065]
        transparent=new('BsdfTransparent',343,410)
        p.inputs['Roughness'].default_value=.034
        # Thin panorama laminate, written as a deterministic transmissive filter for Cycles.
        transparent.inputs[0].default_value=(.993,.998,.999,1)
        source=transparent.outputs[0]
        m.surface_render_method='BLENDED'
    if desc['id']=='earth':
        emission=new('Emission',430,280);L.new(base,emission.inputs[0]);source=emission.outputs[0]
    L.new(source,out.inputs['Surface'])
    return m

class BPart(Part):
    """Parametric recipe retained until modeled in BMesh. No pre-export mesh import."""
    def __init__(self,*a):
        super().__init__(*a)
        self.blocks=defaultdict(list);self.cones=defaultdict(list);self.curves=defaultdict(list)
    def child(self,name,p=(0,0,0),r=None):
        g=BPart(name,p,r);self.kids.append(g);return g
    def box(self,m,p,size,r=None,b=0):
        width=float(min(b,.45*min(size)))
        self.blocks[round(width,6)].append((m,np.array(p,float),np.asarray(size,float),rot(r)))
    def cyl(self,m,a,b,rad,n=12,rad2=None,cap=True):
        a=np.array(a,float);b=np.array(b,float)
        h=float(np.linalg.norm(b-a))
        if h<=1e-7:return
        self.cones[(n,bool(cap))].append((m,(a+b)*.5,h,basis(b-a),rad,rad if rad2 is None else rad2))
    def pipe(self,m,points,rad,n=8):
        self.curves[(m,float(rad),int(n))].append((False,points))
    def ring(self,m,p,normal,rad,tube,n=24,k=6):
        c=circ(n)@basis(normal)[:,:2].T
        self.curves[(m,float(tube),int(k))].append((True,c*rad+p))
@lru_cache(128)
def prototype(kind='box',n=8,cap=True):
    bm=bmesh.new()
    if kind=='box':
        bmesh.ops.create_cube(bm,size=1.)
    else:
        bmesh.ops.create_cone(bm,cap_ends=cap,cap_tris=False,segments=n,radius1=1.,radius2=1.,depth=1.)
    bm.verts.index_update();bm.faces.index_update();bm.normal_update()
    v=np.array([list(a.co) for a in bm.verts],float)
    faces=[tuple(k.index for k in f.verts) for f in bm.faces]
    bm.free();return v,faces
class Context:
    def __init__(self,collection,root):
        self.collection=collection;self.root=root
    def mat(self,m):return material(m)
    def ground(self,x,z):
        pt=GEO.ray_cast(Vector((x,-z,200.)),Vector((0.,0.,-1.)))[0]
        return pt.z if pt else -2.6

def object3d(c,name,parent,data=None,matrix_local=None):
    ob=bpy.data.objects.new(name,data);c.objects.link(ob)
    if parent:ob.parent=parent
    if matrix_local is not None:ob.matrix_basis=matrix_local
    if data is None:ob.empty_display_size=.126
    COUNTS[ob.type]+=1
    return ob
def uv_planar(vertices,normals,scale):
    axis=np.argmax(abs(normals),axis=1)
    return np.where((axis==0)[:,None],vertices[:,[2,1]],np.where((axis==1)[:,None],vertices[:,[0,2]],vertices[:,[0,1]]))/scale

def surface(c,parent,name,v,faces,mats,indices,uv=None,normals=None,tiling=None):
    global GEO
    if not len(v):return
    mesh=bpy.data.meshes.new(name)
    # Recenter each mesh on its own local edit pivot, retaining its assembly frame.
    midpoint=(v.max(0)+v.min(0))*.5
    mesh.from_pydata((v-midpoint).tolist(),[],faces)
    for m in mats:mesh.materials.append(material(m))
    if indices is not None:mesh.polygons.foreach_set('material_index',np.asarray(indices,dtype='i'))
    mesh.update()
    ob=object3d(c,name,parent,mesh,Matrix.Translation(vec(midpoint)))
    count=len(mesh.loops);corners=np.empty(count,dtype='i');mesh.loops.foreach_get('vertex_index',corners)
    if normals is not None:
        mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
        mesh.normals_split_custom_set_from_vertices(np.ascontiguousarray(normals,dtype='f'))
    if uv is None:
        normal=np.empty((len(faces),3),'f');mesh.polygons.foreach_get('normal',normal.ravel())
        sizes=np.empty(len(faces),dtype='i');mesh.polygons.foreach_get('loop_total',sizes)
        scales=np.array([{'fines':8.,'deck':2.}.get(mat(m)['tex'],1.4) for m in mats])
        if indices is not None:
            a=np.repeat(scales[np.array(indices)],sizes)[:,None]
        else:a=scales[0]
        flat=uv_planar(v[corners],np.repeat(normal,sizes,axis=0),a)
    else:flat=uv[corners]
    uvmap=mesh.uv_layers.new(name='Plate UV')
    uvmap.data.foreach_set('uv',np.ascontiguousarray(flat,dtype='f').ravel())
    if mats==['regolith'] and len(v)>50000 and GEO is None:
        GEO=BVHTree.FromPolygons((v[:,[0,2,1]]*[1,-1,1]).tolist(),faces,all_triangles=True)
    return ob
def panels(c,g,anchor):
    for w,items in g.blocks.items():
        u,f=prototype()
        verts=[];faces=[];indices=[];palette={}
        for m,p,size,r in items:
            shift=len(verts)*8
            verts.append((u*size)@r.T+p)
            faces.extend(tuple(shift+i for i in face) for face in f)
            indices.extend([palette.setdefault(m,len(palette))]*len(f))
        o=surface(c,anchor,g.name+' / Panels',np.concatenate(verts),faces,list(palette),indices)
        if w>0:
            mod=o.modifiers.new('Edge break %.1f mm'%(w*1000),'BEVEL')
            mod.width=w;mod.segments=1;mod.limit_method='ANGLE';mod.angle_limit=.61
            mod.use_clamp_overlap=True;mod.affect='EDGES'
    if g.cones:
        vs=[];faces=[];indices=[];palette={};offset=0
        for (n,cap),batch in g.cones.items():
            profile,fs=prototype('cylinder',n,cap)
            for m,p,h,R,a,b in batch:
                v=profile.copy()
                v[:,:2]*=np.where(v[:,2:3]<0.,a,b);v[:,2]*=h
                vs.append(v@R.T+p)
                faces.extend(tuple(offset+i for i in face) for face in fs)
                indices.extend([palette.setdefault(m,len(palette))]*len(fs))
                offset+=len(v)
        ob=surface(c,anchor,g.name+' / Turned parts',np.concatenate(vs),faces,list(palette),indices)
        # Sidewalls shade continuously up to a physical rim.
        mesh=ob.data
        bm=bmesh.new();bm.from_mesh(mesh);bm.normal_update()
        for f in bm.faces:f.smooth=True
        for e in bm.edges:e.smooth=len(e.link_faces)==2 and e.calc_face_angle(2.)<1.092
        bm.to_mesh(mesh);bm.free();mesh.update()
    for (m,rad,n),paths in g.curves.items():
        curve=bpy.data.curves.new(g.name+' / Tube','CURVE')
        curve.dimensions='3D';curve.resolution_u=1;curve.bevel_depth=rad
        curve.bevel_resolution=min(5,max(0,round((n-4)*.5)));curve.use_fill_caps=True
        curve.materials.append(material(m))
        o=object3d(c,g.name+' / Pipe %.0f'% (rad*2000),anchor,curve)
        for closed,pts in paths:
            ptr=np.array(pts,dtype='f');sp=curve.splines.new('POLY')
            sp.points.add(len(ptr)-1);sp.use_cyclic_u=closed
            sp.points.foreach_set('co',np.column_stack([ptr,np.ones(len(ptr),'f')]).ravel())
    # Hand-authored profiles, lathed reflectors, cushioning and crater triangles.
    for m,pieces in g.meshes.items():
        batches=defaultdict(list)
        for v,f,uv,n in pieces:batches[(uv is not None,n is not None)].append((v,f,uv,n))
        for (mapped,smooth),chunks in batches.items():
            vs=[];fs=[];us=[];ns=[];n0=0
            for v,t,tex,normal in chunks:
                vs.append(v);fs.append(t+n0);n0+=len(v)
                if mapped:us.append(tex)
                if smooth:ns.append(normal)
            shade=m if isinstance(m,str) else m[0]
            surface(c,anchor,g.name+' / '+shade,np.concatenate(vs),np.concatenate(fs).tolist(),[m],None,
                np.concatenate(us) if us else None,np.concatenate(ns) if ns else None)

def motion(o,g):
    a=g.anim;channel=a['axis'];dim='xyz'.index(channel[-1]);angular=channel.startswith('r')
    data='rotation_euler' if angular else 'location'
    o['tc_channel']=channel;o['tc_kind']=a['mode'] if isinstance(a['mode'],str) else 'tangent'
    o.rotation_mode='XYZ'
    offset=getattr(o,data)[dim]
    scale=math.pi/180 if angular else 1.
    o.animation_data_create()
    action=bpy.data.actions.new('TC / '+g.name);o.animation_data.action=action
    fc=action.fcurves.new(data_path=data,index=dim)
    k=np.array(a['keys'],float);times=k[:,0]*FPS+1;v=offset+k[:,1]*scale
    speeds=np.array(a['mode'] if isinstance(a['mode'],list) else np.zeros(len(k)))*scale/FPS
    keys=fc.keyframe_points;keys.add(len(k))
    for i,t in enumerate(times):
        key=keys[i];key.co=(t,v[i]);key.interpolation='LINEAR' if a['mode']=='linear' else 'BEZIER'
        key.handle_left_type='FREE';key.handle_right_type='FREE'
        left=(times[i]-times[i-1])/3 if i else 1.
        right=(times[i+1]-times[i])/3 if i<len(times)-1 else 1.
        key.handle_left=(t-left,v[i]-left*speeds[i]);key.handle_right=(t+right,v[i]+right*speeds[i])
    fc.update();fc.modifiers.new('CYCLES')

def assembly(c,g,parent,dyn,chain,level=0):
    local=matrix(g.p,g.r)
    M=chain@local
    pivot=object3d(c,g.name,dyn if g.anim else parent,None,M if g.anim else local)
    pivot['tc_name']=g.name
    if g.anim:
        motion(pivot,g);dyn=pivot;M=Matrix.Identity(4)
        pivot.empty_display_type='ARROWS';pivot.empty_display_size=.39
    panels(c,g,pivot)
    for name,p,size,R in g.solids:
        o=object3d(c,'COL | '+name,pivot,None,matrix(p,R))
        o.empty_display_type='CUBE';o.empty_display_size=.5;o.scale=vec(size)
        o['tc_collider']=name;o.hide_render=True;o.hide_set(True)
    for p,col,power,radius in g.lights:
        light=bpy.data.lights.new('Service luminaire','POINT');light.color=lin(col)
        light.energy=power*7.3;light.shadow_soft_size=.22;light.use_custom_distance=True;light.cutoff_distance=radius
        o=object3d(c,'LUX | '+g.name,pivot,light,Matrix.Translation(vec(p)))
        o['tc_light']=col
    for child in g.kids:assembly(c,child,pivot,dyn,M,level+1)

def camera_and_sun():
    c=bpy.data.collections.new('90 | Photometry + cameras')
    SCENE.collection.children.link(c)
    def camera(label,eye,target,fov):
        cam=bpy.data.cameras.new(label)
        cam.clip_start=.05;cam.clip_end=2200.;cam.angle=math.radians(fov)
        ob=object3d(c,label,None,cam)
        ob.location=CHANGE@vec(eye);ob.rotation_euler=(CHANGE@vec(target)-ob.location).to_track_quat('-Z','Y').to_euler()
        return ob
    SCENE.camera=camera('01 / Arrival',(0,1.62,-2.69),(0,1.62,-30),88)
    camera('02 / Survey',(-10.2,1.62,-3.79),(-5,-.33,-14),63)
    camera('03 / Glasshouse',(0,1.62,17.42),(-4,1.26,15.6),90)
    camera('04 / Field site',(-10,-.98,52),(1.5,-1.34,63.1),77)
    camera('05 / Relay',(10.8,1.62,-3.77),(13,2.6,-25),82)
    camera('06 / Cargo',(-.34,1.62,24),(3.5,1.54,24),86)
    camera('07 / Flyover',(40,24,54),(-4,2,-29),73)
    data=bpy.data.lights.new('Sun 22 deg','SUN');data.energy=6.18;data.angle=math.radians(.53)
    data.color=[1,.963,.92];sun=object3d(c,'Sun | low incidence',None,data)
    sun.location=CHANGE@vec([-77,38,52]);sun.rotation_euler=(-sun.location).to_track_quat('-Z','Y').to_euler()
    if not SCENE.world:SCENE.world=bpy.data.worlds.new('Vacuum')
    SCENE.world.use_nodes=True;SCENE.world.node_tree.nodes.get('Background').inputs[1].default_value=0.
    SCENE.render.engine='CYCLES';SCENE.cycles.samples=128;SCENE.cycles.use_denoising=False
    SCENE.cycles.max_bounces=5;SCENE.cycles.transparent_max_bounces=12
    SCENE.render.resolution_x=1600;SCENE.render.resolution_y=900;SCENE.render.resolution_percentage=100
    SCENE.render.film_transparent=False;SCENE.render.image_settings.file_format='PNG'
    SCENE.view_settings.view_transform='AgX';SCENE.view_settings.exposure=.12;SCENE.cycles.sample_clamp_indirect=4.5
    SCENE.render.fps=FPS;SCENE.frame_end=100*FPS
    SCENE.unit_settings.system='METRIC';SCENE.unit_settings.scale_length=1.
    for i,n in [(1,'Arrival'),(601,'East inspection'),(1486,'Return traverse'),(2480,'West inspection')]:
        SCENE.timeline_markers.new(n,frame=i)
    SCENE.frame_set(1)
def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    parser=argparse.ArgumentParser()
    parser.add_argument('--only',default=','.join(MODULES))
    parser.add_argument('--out',type=Path,default=WORK/'TerminatorCity.blend')
    parser.add_argument('--extras',default='blender_concourse,blender_skyline,blender_geology,blender_lander')
    options=parser.parse_args(args)
    start=time.monotonic()
    if bpy.data.filepath:raise RuntimeError('Start a fresh factory process to protect any open project')
    for ob in list(bpy.data.objects):bpy.data.objects.remove(ob,do_unlink=True)
    for c in list(bpy.data.collections):bpy.data.collections.remove(c)
    SCENE.name='Terminator City  •  Mare Sector 03'
    for module in options.only.split(','):
        i=MODULES.index(module);name=TITLES[i]
        c=bpy.data.collections.new('%02d | %s'%(i+1,name));SCENE.collection.children.link(c)
        root=object3d(c,'AREA | '+name,None,None,CHANGE)
        root['tc_module']=module
        recipe=BPart(name)
        if module=='earth':sky(recipe)
        else:importlib.import_module(module).build(recipe)
        assembly(c,recipe,root,root,Matrix.Identity(4))
        print('MODEL',module,round(time.monotonic()-start,2),'s',dict(COUNTS),flush=True)
    for module in filter(None,options.extras.split(',')):
        name=module.removeprefix('blender_')
        c=bpy.data.collections.new('20 | '+name.title());SCENE.collection.children.link(c)
        root=object3d(c,'DETAIL | '+name,None);root['tc_module']=name
        importlib.import_module(module).model(Context(c,root))
        print('DETAIL',module,len(c.all_objects),flush=True)
    camera_and_sun()
    note=bpy.data.texts.new('00 READ ME')
    note.write('TERMINATOR CITY  |  Blender master   •   1 unit = 1 m, +Z up\n\nUse the collection list to isolate an area. Every module was modeled in this scene via Python and BMesh.\nPanels retain their edge treatment, service tubes remain editable curves.\nAnimated machine pivots use cyclic F-curves. COL empties are box boundaries, hidden from render.\nFrame 1 is the arrival pose. Timeline is 100 seconds at 30 FPS.\nTo export the saved master to the VRChat scene see the supplied Source scripts.\n')
    for source in sorted(HERE.glob('*.py')):
        text=bpy.data.texts.new('source / '+source.name);text.write(source.read_text());text.use_module=False
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            v=a.spaces.active
            v.clip_start=.046;v.clip_end=2200
            v.region_3d.view_perspective='CAMERA'
            v.overlay.show_overlays=False;v.shading.color_type='MATERIAL'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(options.out.resolve()),compress=True)
    print('BLENDER_MODEL_OK',str(options.out),len(bpy.data.objects),len(bpy.data.materials),len(bpy.data.actions),round(time.monotonic()-start,2))
if __name__=='__main__':main()
