"""Read the saved .blend as the geometry and motion authority. Run in Blender.
The intermediate files are typed JSON and uncompressed NPZ. No external model loader.
"""
import bpy,sys,math,json,time,hashlib,os
from pathlib import Path
from collections import Counter,defaultdict
from mathutils import Matrix,Vector
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from surfaces import mat
ROOT=HERE.parent
OUT=ROOT/'working'
OUT.mkdir(exist_ok=True)
SC=bpy.context.scene
SC.frame_set(1)
D=bpy.context.evaluated_depsgraph_get()
D.update()
C_INV=Matrix.Rotation(-math.pi/2,4,'X')
DATA={};COUNTS=Counter();MODULES=[];REPORT={};IDENTITY=Matrix.Identity(4)
def array(a):return np.asarray(a,dtype=float)
def xyz(a):return np.round(np.asarray(a,float),7).tolist()
def get(sequence,prop,k=1,dtype='f'):
    target=np.empty(len(sequence)*k,dtype=dtype);sequence.foreach_get(prop,target)
    return target.reshape(-1,k) if k>1 else target
def hexcolor(linear):
    v=np.clip(np.asarray(linear),0,1);q=np.where(v<=.0031308,v*12.92,1.055*v**(1/2.4)-.055)
    return '#'+bytes(np.rint(q*255).astype('u1')).hex()
def qxyzw(q):
    q=q.normalized();a=np.array([q.x,q.y,q.z,q.w])
    a[abs(a)<1e-6]=0
    return (a/np.linalg.norm(a)).tolist()
def mkey(m):
    if m is None:raise RuntimeError('Missing Blender material slot')
    if 'tc_mat' not in m:raise RuntimeError('Use a TC material slot. Unknown '+m.name)
    key=json.loads(m['tc_mat'])
    if isinstance(key,list):key=tuple(key)
    record=mat(key)
    if m.use_nodes:
        tint=m.node_tree.nodes.get('TC_Tint')
        if tint:
            col=hexcolor(tint.outputs[0].default_value[:3])
            if col.lower()!=record['color'].lower():key=(key[0] if isinstance(key,tuple) else key,col)
        p=next((node for node in m.node_tree.nodes if node.type=='BSDF_PRINCIPLED'),None)
        if p and key!='glass':
            o=mat(key)
            o['metal']=round(p.inputs['Metallic'].default_value,5)
            o['rough']=round(p.inputs['Roughness'].default_value,5)
            if o['emission']>0 and key!='earth':
                o['emission']=round(p.inputs['Emission Strength'].default_value/1.7,5)
            OVERRIDES[o['id']]=o
    return key
OVERRIDES={}
def extract_fcurve(o):
    angular=o['tc_channel'].startswith('r');axis='xyz'.index(o['tc_channel'][-1])
    path='rotation_euler' if angular else 'location'
    action=o.animation_data.action
    fc=action.fcurves.find(path,index=axis)
    assert fc and any(m.type=='CYCLES' for m in fc.modifiers),o.name
    frames=[];speed=[];fps=SC.render.fps/SC.render.fps_base
    scale=180/math.pi if angular else 1.
    pts=fc.keyframe_points;start=pts[0].co[1]
    linear=all(k.interpolation=='LINEAR' for k in pts)
    assert linear or all(k.interpolation=='BEZIER' for k in pts)
    for i,k in enumerate(pts):
        t,y=k.co
        frames.append([round((t-1)/fps,6),round((y-start)*scale,8)])
        if not linear:
            handle=k.handle_right if i<len(pts)-1 else k.handle_left
            speed.append((handle.y-y)/max(1e-15,abs(handle.x-t))*(1 if handle.x>t else -1)*fps*scale)
    mode='linear' if linear else ('ease' if max(map(abs,speed))<1.e-10 else speed)
    assert abs(frames[0][0])<1.e-5 and abs(frames[0][1])<1.e-5
    assert abs((frames[-1][1]+180)%360-180)<1e-4 if angular else abs(frames[-1][1])<1e-4
    COUNTS['animated_transforms']+=1
    return dict(axis=o['tc_channel'],keys=frames,mode=mode)
def newnode(name,transform=IDENTITY,animation=None):
    p,q,s=transform.decompose()
    assert max(abs(v-1) for v in s)<1.e-5,(name,s)
    return dict(name=name,p=xyz(p),q=qxyzw(q),anim=animation,geometry=defaultdict(list),lights=[],solids=[],kids=[])
def ingest(o,inv,node):
    current=o.evaluated_get(D)
    relative=inv@current.matrix_world
    p,q,scale=relative.decompose()
    if 'tc_collider' in o:
        node['solids'].append(dict(name=o['tc_collider'],p=xyz(p),size=xyz(scale),q=qxyzw(q)))
        COUNTS['colliders']+=1
    if 'tc_light' in o:
        node['lights'].append(dict(p=xyz(p),color=hexcolor(current.data.color),power=current.data.energy/7.3,range=current.data.cutoff_distance))
        COUNTS['baked_lights']+=1
    if 'tc_channel' in o:
        parent=node;node=newnode(o.get('tc_name',o.name),relative,extract_fcurve(o))
        parent['kids'].append(node);inv=current.matrix_world.inverted()
    if o.type in ('MESH','CURVE','FONT','SURFACE') and not o.hide_render:
        mesh=current.to_mesh(preserve_all_data_layers=True,depsgraph=D)
        try:
            if len(mesh.polygons):
                mesh.calc_loop_triangles()
                v=get(mesh.vertices,'co',3)
                index=get(mesh.loops,'vertex_index',dtype='i')
                normals=get(mesh.corner_normals,'vector',3)
                loops=get(mesh.loop_triangles,'loops',3,'i')
                slots=get(mesh.polygons,'material_index',dtype='i')[get(mesh.loop_triangles,'polygon_index',dtype='i')]
                M=array(relative)
                coords=(v@M[:3,:3].T+M[:3,3]).astype('f')
                normals=normals@np.linalg.inv(M[:3,:3])
                normals=(normals/np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1.e-15)).astype('f')
                if np.linalg.det(M[:3,:3])<0:loops=loops[:,::-1]
                uv=get(mesh.uv_layers.active.data,'uv',2) if mesh.uv_layers.active else None
                if o.type=='CURVE':uv=None
                if uv is not None:assert np.isfinite(uv).all(),o.name
                for si in np.unique(slots):
                    key=mkey(mesh.materials[si])
                    ids=loops[slots==si].reshape(-1)
                    triangles=np.arange(len(ids),dtype='i').reshape(-1,3)
                    node['geometry'][key].append((coords[index[ids]],triangles,None if uv is None else uv[ids],normals[ids]))
                    COUNTS['evaluated_triangles']+=len(triangles)
                COUNTS['evaluated_objects']+=1
        finally:current.to_mesh_clear()
    for child in sorted(o.children,key=lambda o:o.name):
        ingest(child,inv,node)
def pack(node):
    geometry=[]
    for key,batches in node.pop('geometry').items():
        prefix='m'+str(len(DATA)//3)
        vs=[];ns=[];uvs=[]
        for v,t,uv,n in batches:
            vs.append(v);ns.append(n)
            if uv is None:
                axis=np.argmax(abs(n),axis=1)
                uv=np.where((axis==0)[:,None],v[:,[2,1]],np.where((axis==1)[:,None],v[:,[0,2]],v[:,[0,1]]))/1.4
            uvs.append(uv)
        DATA[prefix+'v']=np.concatenate(vs);DATA[prefix+'n']=np.concatenate(ns);DATA[prefix+'u']=np.concatenate(uvs)
        geometry.append([key,prefix])
    node['geometry']=geometry
    for k in node['kids']:pack(k)
def main():
    top=[o for o in SC.objects if 'tc_module' in o]
    assert top and len(bpy.data.actions)>0,'Open the authored .blend, not an empty scene'
    for o in sorted(top,key=lambda o:o.users_collection[0].name):
        name=o['tc_module'];group=newnode(name)
        before=COUNTS['evaluated_triangles']
        ingest(o,C_INV,group);MODULES.append(group);pack(group)
        REPORT[name]=COUNTS['evaluated_triangles']-before
        print('READ',name,REPORT[name],flush=True)
    packed=sum(bool(i.packed_file) for i in bpy.data.images)
    assert packed>=9
    (OUT/'maps').mkdir(exist_ok=True)
    for im in bpy.data.images:
        if im.packed_file:
            label=Path(im.filepath).name
            assert label.endswith('.png') and label not in ('.','..') and not any(c in label for c in ('/',chr(92)))
            (OUT/'maps'/label).write_bytes(im.packed_file.data)
    check=dict(blender=bpy.app.version_string,file=Path(bpy.data.filepath).name,sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
        objects=len(SC.objects),collections=len(bpy.data.collections),object_types=dict(Counter(o.type for o in SC.objects)),materials=len([m for m in bpy.data.materials if 'tc_mat' in m]),
        modifiers=dict(Counter(m.type for o in SC.objects for m in o.modifiers)),packed_images=packed,actions=len(bpy.data.actions),fps=SC.render.fps,
        units=SC.unit_settings.system,unit_scale=SC.unit_settings.scale_length,modules=REPORT,export=dict(COUNTS))
    (OUT/'blender-check.json').write_text(json.dumps(check,indent=2))
    (OUT/'authored.json').write_text(json.dumps(dict(modules=MODULES,materials=OVERRIDES),separators=(',',':')))
    np.savez(OUT/'authored.npz',**DATA)
    print('READBACK_OK',json.dumps(check))
if __name__=='__main__':main()
