"""Optional visual exchange file. Run after build.py, with --blender for an import test.

One glTF 2.0 scene contains the model roots, a camera, light rig, PNGs and a
single timeline. The visual exchange deliberately omits VRChat and Unity data.
"""
from pathlib import Path
import hashlib
import json
import math
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'working'
OUT = WORK / 'glb'
FILE = OUT / 'TerminatorCity.glb'
FPS = 60
PUNCTUAL = 'KHR_lights_punctual'
STRENGTH = 'KHR_materials_emissive_strength'
UNLIT = 'KHR_materials_unlit'


def blender_check():
    """Run only inside a new headless Blender process, using its installed importer."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = 30
    result = bpy.ops.import_scene.gltf(filepath=str(FILE), export_import_convert_lighting_mode='COMPAT')
    assert result == {'FINISHED'}
    meshes = [o for o in sc.objects if o.type == 'MESH']
    anim = [o for o in sc.objects if o.animation_data and o.animation_data.action]
    packed = [i.name for i in bpy.data.images if i.packed_file]
    obs = {}
    if {'Kestrel_06','Hub_01','Level','Reach'} <= set(bpy.data.objects.keys()):
        assert bpy.data.objects['Hub_01'].parent.name == 'Kestrel_06'
        assert bpy.data.objects['Level'].parent.name == 'Reach'
        assert bpy.data.objects['Reach'].parent.name.endswith('Elevation')
        # Blender maps glTF +X to +X, +Y to +Z and +Z to -Y.
        for t in (0,10,25,27,50,75,100):
            sc.frame_set(30*t)
            hub = bpy.data.objects['Hub_01'].rotation_quaternion.normalized()
            obs[t] = [round(bpy.data.objects['Kestrel_06'].location.x,5),
                      *[round(k,6) for k in hub],round(bpy.data.objects['Level'].matrix_world.translation.z,5)]
        assert [obs[i][0] for i in (0,10,25,75,100)] == [-5.,10.,27.,-27.,-5.]
        assert obs[27][-1] < obs[0][-1]-.36
        assert abs(abs(obs[10][1])-abs(math.cos(15/.66/2))) < 1.e-4
    result = dict(blender=bpy.app.version_string, triangles=sum(len(o.data.polygons) for o in meshes),
                  meshes=len(meshes), animated_objects=len(anim), packed_images=sorted(packed),
                  lights=sum(o.type == 'LIGHT' for o in sc.objects),
                  cameras=sum(o.type == 'CAMERA' for o in sc.objects),
                  sample_fields=['rover_x_m','wheel_w','wheel_x','wheel_y','wheel_z','wrist_height_m'],
                  samples_seconds=obs)
    (OUT/'blender-check.json').write_text(json.dumps(result,indent=2),encoding='utf8')


if '--audit-blender' in sys.argv:
    blender_check()
else:
    import numpy as np
    from scipy.spatial.transform import Rotation


def linear_rgb(hex_color):
    rgb = np.array(list(bytes.fromhex(hex_color.lstrip('#'))))/255.
    return np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4).tolist()


def signal(anim,t):
    """Evaluate an authored segment with the same Hermite tangents as view.js."""
    x,y = np.array(anim['keys']).T
    i = np.clip(np.searchsorted(x,t)-1,0,len(x)-2)
    dt = x[i+1]-x[i]
    u = (t-x[i])/dt
    if anim['mode']=='linear':
        return y[i]+(y[i+1]-y[i])*u
    m = np.zeros_like(x) if anim['mode']=='ease' else np.array(anim['mode'])
    return (y[i]+(y[i+1]-y[i])*u*u*(3-2*u)
            +dt*u*(1-u)*((1-u)*m[i]-u*m[i+1]))


def sample(node,duration):
    a = node['anim']
    period = a['keys'][-1][0]
    cycles = int(round(duration/period,8))
    ts = [0.]
    for k in range(cycles):
        for j,((t0,v0),(t1,v1)) in enumerate(zip(a['keys'],a['keys'][1:])):
            # Cubic interpolation error bound (max curvature / (8 * n^2)).
            # Keep a small angular step as some editors use normalized lerp.
            dt,dv=t1-t0,v1-v0
            if a['mode']=='linear':
                m0=m1=dv
            elif a['mode']=='ease':
                m0=m1=0.
            else:
                m0,m1=dt*a['mode'][j],dt*a['mode'][j+1]
            curvature=max(abs(6*dv-4*m0-2*m1),abs(-6*dv+2*m0+4*m1))
            turning=a['axis'].startswith('r')
            limit=.003 if turning else .00005
            count=max(1,math.ceil(math.sqrt(curvature/(8*limit))))
            if dv or m0 or m1:
                count=max(count,math.ceil(dt*FPS))
            if turning:
                count=max(count,math.ceil(max(abs(m0),abs(m1),abs(3*dv-m0-m1))/6.))
            ts.extend(k*period+np.linspace(t0,t1,count+1)[1:])
    if ts[-1] < duration-1.e-6:
        ts.append(duration)
    ts = np.asarray(ts)
    values = signal(a,np.mod(np.minimum(ts,cycles*period),period))
    axis = np.eye(3)['xyz'.index(a['axis'][-1])]
    if a['axis'].startswith('r'):
        rotation = Rotation.from_quat(node['q'])*Rotation.from_rotvec(np.radians(values)[:,None]*axis)
        out = rotation.as_quat()
        # Keep the sign continuous across full revolutions and period boundaries.
        flip = (out[1:]*out[:-1]).sum(axis=1) < 0
        out[1:] *= np.cumprod(np.where(flip,-1,1))[:,None]
        return ts,out,'rotation'
    return ts,np.array(node['p'])+values[:,None]*axis,'translation'


def arrays(raw,b):
    n = b['vc']
    o = b['offset']
    pos = np.frombuffer(raw,'<f4',3*n,o).reshape(-1,3)
    normals = np.frombuffer(raw,'i1',3*n,o+12*n).reshape(-1,3).astype('f')
    normals /= np.linalg.norm(normals,axis=1,keepdims=True)
    # Skip four bytes of lighting per vertex. Lighting is editor-adjustable.
    uv = np.frombuffer(raw,'<i4',2*n,o+19*n).reshape(-1,2).astype('f')/8192.
    uv[:,1] = 1.-uv[:,1]
    idx = np.frombuffer(raw,'<u4',3*b['tc'],o+27*n)
    assert idx.max()<n and np.isfinite(normals).all()
    return pos,normals,uv,idx


def records(nodes):
    for n in nodes:
        yield n
        yield from records(n['kids'])


def pad4(data,pad=b'\0'):
    return data+pad*(-len(data)%4)


class Writer:
    def __init__(self,world,raw):
        self.world = world
        self.raw = raw
        self.bin = bytearray()
        self.textures,self.materials,self.shared = {},{},{}
        self.lights = []
        self.timeline = dict(name='Terminator City | Service cycle',samplers=[],channels=[])
        self.duration = max((n['anim']['keys'][-1][0] for n in records(world['nodes']) if n['anim']),default=1.)
        self.joints = {}
        self.names = set()
        self.doc = dict(asset=dict(version='2.0',generator='Terminator City / glb.py',
                          extras=dict(glyphLicense=Path(__file__).with_name('LICENSE-Fonts.txt').read_text(encoding='utf8'))),
                        scene=0,nodes=[],meshes=[],materials=[],accessors=[],bufferViews=[],
                        samplers=[dict(magFilter=9729,minFilter=9987),
                                  dict(magFilter=9729,minFilter=9729,wrapS=33071,wrapT=33071)],
                        textures=[],images=[],animations=[self.timeline],
                        extensionsUsed=[PUNCTUAL,STRENGTH,UNLIT],
                        extensions={PUNCTUAL:dict(lights=self.lights)})

    def add(self,field,obj):
        dest = self.doc[field]
        dest.append(obj)
        return len(dest)-1

    def view(self,data,target=None):
        v = dict(buffer=0,byteOffset=len(self.bin),byteLength=len(data))
        if target:
            v['target']=target
        self.bin.extend(pad4(data))
        return self.add('bufferViews',v)

    def accessor(self,arr,target=None,bounds=False):
        typ = '<f4' if target!=34963 else ('<u2' if arr.max()<65535 else '<u4')
        raw = np.asarray(arr,dtype=typ)
        shape = 'SCALAR' if raw.ndim==1 else 'VEC%d'%raw.shape[1]
        data = raw.tobytes()
        if not target:
            key = shape,hashlib.sha256(data).digest()
            if key in self.shared:
                return self.shared[key]
        acc = dict(bufferView=self.view(data,target),componentType={'<u2':5123,'<u4':5125,'<f4':5126}[typ],
                   type=shape,count=len(raw))
        if bounds:
            acc.update(min=np.atleast_1d(raw.min(axis=0)).tolist(),max=np.atleast_1d(raw.max(axis=0)).tolist())
        idx = self.add('accessors',acc)
        if not target:
            self.shared[key]=idx
        return idx

    def texture(self,name):
        if name not in self.textures:
            image = (WORK/'maps'/(name+'.png')).read_bytes()
            src = self.add('images',dict(name=name,bufferView=self.view(image),mimeType='image/png'))
            self.textures[name] = self.add('textures',dict(name=name,source=src,
                                           sampler=int(name in ('glyph','earth'))))
        return dict(index=self.textures[name])

    def material(self,m):
        name = m['id']
        if name in self.materials:
            return self.materials[name]
        rgb = linear_rgb(m['color'])
        pbr = dict(baseColorFactor=[*rgb,m['opacity']],metallicFactor=m['metal'],roughnessFactor=m['rough'])
        mat = dict(name=name,pbrMetallicRoughness=pbr)
        if m['tex']:
            pbr['baseColorTexture'] = self.texture(m['tex'])
        if m['tex']=='glyph':
            mat.update(alphaMode='MASK',alphaCutoff=.45)
        if m['opacity']<1:
            mat.update(alphaMode='BLEND',doubleSided=True)
        if name=='earth':
            mat['extensions']={UNLIT:{}}
        elif m['emission']>0:
            mat['emissiveFactor']=rgb
            if m['tex']:
                mat['emissiveTexture']=self.texture(m['tex'])
            mat['extensions']={STRENGTH:dict(emissiveStrength=m['emission'])}
        self.materials[name]=self.add('materials',mat)
        return self.materials[name]

    def primitive(self,b):
        pos,norm,uv,idx = arrays(self.raw,b)
        at = dict(POSITION=self.accessor(pos,34962,True),NORMAL=self.accessor(norm,34962))
        if b['mat']['tex']:
            at['TEXCOORD_0']=self.accessor(uv,34962)
        return dict(attributes=at,indices=self.accessor(idx,34963),material=self.material(b['mat']))

    def node(self,n,parent=''):
        name = n['name']
        if name in self.names:
            name = parent+'.'+name
        initial,number = name,1
        while name in self.names:
            name = initial+'.%03d'%number
            number+=1
        self.names.add(name)
        out = dict(name=name,translation=n['p'],rotation=n['q'])
        node = self.add('nodes',out)
        if n['mesh']:
            out['mesh'] = self.add('meshes',dict(name=name,primitives=[self.primitive(b) for b in n['mesh']]))
        if n['anim']:
            self.joints[name]=n
            times,values,path = sample(n,self.duration)
            track = len(self.timeline['samplers'])
            self.timeline['samplers'].append(dict(input=self.accessor(times,bounds=True),
                    output=self.accessor(values),interpolation='LINEAR'))
            self.timeline['channels'].append(dict(sampler=track,target=dict(node=node,path=path)))
            out['extras'] = dict(cycleSeconds=n['anim']['keys'][-1][0])
        kids = [self.node(c,name) for c in n['kids']]
        for j,l in enumerate(n['lights']):
            title = '%s_L%02d'%(name,j+1)
            self.lights.append(dict(name=title,type='point',color=linear_rgb(l['color']),
                                    intensity=l['power']*2.1,range=l['range']))
            kids.append(self.add('nodes',dict(name=title,translation=l['p'],
                         extensions={PUNCTUAL:dict(light=len(self.lights)-1)})))
        if kids:
            out['children']=kids
        return node

    def write(self):
        roots = [self.node(n) for n in self.world['nodes']]
        # glTF cameras and directional lights both aim along their local -Z.
        q = Rotation.align_vectors(np.array(self.world['sun']),np.array([0.,0.,1.]))[0]
        self.lights.append(dict(name='Sun',type='directional',color=[1.,.957,.890],intensity=6.56))
        roots.append(self.add('nodes',dict(name='Sun',rotation=q.as_quat().tolist(),
                             extensions={PUNCTUAL:dict(light=len(self.lights)-1)})))
        self.doc['cameras']=[dict(name='Observatory',type='perspective',
                            perspective=dict(yfov=math.radians(58),znear=.05,zfar=2200.))]
        roots.append(self.add('nodes',dict(name='Observatory',translation=[0.,1.62,-2.69],camera=0)))
        self.doc['scenes']=[dict(name='Terminator City',nodes=roots)]
        self.doc['buffers']=[dict(byteLength=len(self.bin))]
        if not self.joints:
            del self.doc['animations']
        self.doc['extensionsUsed']=[PUNCTUAL]+[name for name in (STRENGTH,UNLIT)
                if any(name in m.get('extensions',{}) for m in self.doc['materials'])]
        js = pad4(json.dumps(self.doc,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode(),b' ')
        size = 28+len(js)+len(self.bin)
        with FILE.open('wb') as fp:
            fp.write(struct.pack('<4sIII4s',b'glTF',2,size,len(js),b'JSON'))
            fp.write(js)
            fp.write(struct.pack('<I4s',len(self.bin),b'BIN\0'))
            fp.write(self.bin)


def check(writer):
    """Read the finished GLB and compare buffers plus 240 Hz motion to the source."""
    binary=FILE.read_bytes()
    magic,version,size,jlen,jtag = struct.unpack_from('<4sIII4s',binary)
    assert (magic,version,size,jtag)==(b'glTF',2,len(binary),b'JSON')
    d=json.loads(binary[20:20+jlen])
    blen,btag=struct.unpack_from('<I4s',binary,20+jlen)
    buf=memoryview(binary)[28+jlen:]
    assert blen==len(buf)==d['buffers'][0]['byteLength'] and btag==b'BIN\0'

    def view(i):
        v=d['bufferViews'][i]
        o,n=v['byteOffset'],v['byteLength']
        assert o%4==0 and n+o<=blen
        return buf[o:o+n]

    def get(i):
        acc=d['accessors'][i]
        data=np.frombuffer(view(acc['bufferView']),{5123:'<u2',5125:'<u4',5126:'<f4'}[acc['componentType']])
        shape=acc['type']
        return data.reshape((acc['count'],) if shape=='SCALAR' else (acc['count'],int(shape[-1])))

    for image in d['images']:
        assert view(image['bufferView'])==(WORK/'maps'/(image['name']+'.png')).read_bytes()
    primitives = [p for m in d['meshes'] for p in m['primitives']]
    blocks = [b for n in records(writer.world['nodes']) for b in n['mesh']]
    triangles=vertices=0
    for p,b in zip(primitives,blocks,strict=True):
        a=p['attributes']
        pos,norm,uv,idx=arrays(writer.raw,b)
        assert np.array_equal(get(a['POSITION']),pos)
        assert np.array_equal(get(a['NORMAL']),norm)
        assert np.allclose(np.linalg.norm(norm,axis=1),1.,atol=1.e-5)
        assert np.array_equal(get(p['indices']),idx)
        mat=d['materials'][p['material']]
        assert mat['name']==b['mat']['id']
        if b['mat']['tex']:
            assert np.array_equal(get(a['TEXCOORD_0']),uv)
        if b['mat']['tex']=='glyph':
            assert mat['alphaMode']=='MASK' and mat['alphaCutoff']==.45
        vertices+=len(pos)
        triangles+=len(idx)//3
    timeline=d.get('animations',[{'channels':[]}])[0]
    assert len(timeline['channels'])==len(writer.joints)
    clock=np.linspace(0.,writer.duration,round(240*writer.duration)+1)
    errors={'rotation':0.,'translation':0.}
    for ch in timeline['channels']:
        target=ch['target']
        source=writer.joints[d['nodes'][target['node']]['name']]
        s=timeline['samplers'][ch['sampler']]
        times=get(s['input']).astype(float)
        output=get(s['output']).astype(float)
        assert times[0]==0 and abs(times[-1]-writer.duration)<1.e-4 and np.all(np.diff(times)>0)
        anim=source['anim']
        dim='xyz'.index(anim['axis'][-1])
        period,end_value=anim['keys'][-1]
        stop=np.minimum(clock,int(round(writer.duration/period,8))*period)
        phase=stop/period
        complete=np.floor(phase)
        expected=signal(anim,(phase-complete)*period)+complete*(end_value-anim['keys'][0][1])
        if target['path']=='rotation':
            assert np.all((output[1:]*output[:-1]).sum(axis=1)>0)
            assert np.allclose(np.linalg.norm(output,axis=1),1.,atol=1.e-6)
            q=(Rotation.from_quat(source['q']).inv()*Rotation.from_quat(output)).as_quat()
            # Fixed-axis shortest-path SLERP equals linear interpolation of unwrapped angles.
            values=np.degrees(np.unwrap(2*np.arctan2(q[:,dim],q[:,3])))
        else:
            values=output[:,dim]-source['p'][dim]
        err=float(np.max(np.abs(expected-np.interp(clock,times,values))))
        errors[target['path']]=max(errors[target['path']],err)
    assert errors['translation']<.00015 and errors['rotation']<.01
    return dict(sha256=hashlib.sha256(binary).hexdigest(),bytes=len(binary),triangles=triangles,
                vertices=vertices,meshes=len(d['meshes']),primitives=len(blocks),materials=len(d['materials']),
                images=len(d['images']),lights=len(writer.lights),channels=len(writer.joints),
                duration_s=writer.duration,check_samples_per_channel=len(clock),
                max_rotation_error_deg=errors['rotation'],max_translation_error_m=errors['translation'])


def notes(writer):
    durations=sorted({n['anim']['keys'][-1][0] for n in writer.joints.values()})
    timing='、'.join(f'{p:g}秒周期で{int(round(writer.duration/p,8))}周' for p in durations)
    return f"""# Terminator City　GLB版

地形、居住棟、ローバー、機器を3Dソフトで確認するための交換用ファイルです。VRChat用のシーン、衝突判定、スポーン、操作機能はUnity版を使ってください。

## 開き方

1. Blenderの新規シーンで初期オブジェクトを取り除き、ファイル → インポート → glTF 2.0 から TerminatorCity.glb を読み込みます。照明変換は Unitless を推奨します。
2. Observatory カメラをアクティブにしてカメラ視点に切り替え、ワールド背景を黒にします。地球は約1.66km先の黒い背景を含む平面なので、視点を自由に動かす場合はビューポートの終了距離も2200m以上にしてください。
3. フレーム範囲を0〜{writer.duration:g}秒に合わせて再生します。30fpsなら0〜{writer.duration*30-1:g}フレームです。ローバーは約23秒と73秒に停車し、それぞれ点検アームを伸ばします。

## 変換内容

右手系、Y上、単位m。各部の親子関係を保ち、複数回転もクォータニオンに分解して1本のアニメーションにまとめました。{timing}です。終端で跳ねないように、次の1周が収まらない機器は初期姿勢で待機します。Unity版の各ループは独立して続きます。

元の色、金属度、粗さ、発光、透過、文字のマスクを標準PBRと glTF 拡張で表しました。地球は KHR_materials_unlit、発光の強度は KHR_materials_emissive_strength、光源は KHR_lights_punctual を使用します。照明強度はプレビュー向けの近似です。Unity版の間接光、専用シェーダー、凹凸処理、影、色調補正は移植していません。

再生成する場合は Source 内で build.py の実行後に python src/glb.py を実行します。Blenderが利用できる場合は --blender を付けると別プロセスで読込検査も実行します。文字用の DejaVu Sans Mono Bold のライセンスはGLBのメタデータと配布物のライセンス欄に記載しています。
"""


def main():
    import argparse
    import subprocess
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--blender',action='store_true',help='Import in a new Blender background process')
    ap.add_argument('--validator',nargs='?',const='gltf-validator',help='Optional npm gltf-validator module name or path')
    args=ap.parse_args()
    OUT.mkdir(exist_ok=True,parents=True)
    writer=Writer(json.loads((WORK/'world.json').read_text(encoding='utf8')),(WORK/'world.bin').read_bytes())
    writer.write()
    report=check(writer)
    if args.blender:
        subprocess.run(['blender','-b','-t','2','--factory-startup','--python-exit-code','1',
                        '--python',str(Path(__file__).resolve()),'--','--audit-blender'],check=True)
        imported=json.loads((OUT/'blender-check.json').read_text())
        assert imported['triangles']==report['triangles'] and imported['animated_objects']==report['channels']
        assert imported['lights']==report['lights'] and len(imported['packed_images'])==report['images']
        report['blender']=imported['blender']
    if args.validator:
        js="""const fs=require('fs'), v=require(process.argv[1]);
        const bytes=new Uint8Array(fs.readFileSync('glb/TerminatorCity.glb'));
        v.validateBytes(bytes,{uri:'TerminatorCity.glb'}).then(r=>{
            r.sha256=require('crypto').createHash('sha256').update(bytes).digest('hex');
            fs.writeFileSync('glb/validator-check.json',JSON.stringify(r,null,2));
            if(r.issues.numErrors||r.issues.numWarnings)process.exitCode=1;
        });"""
        subprocess.run(['node','-e',js,args.validator],cwd=WORK,check=True)
        validated=json.loads((OUT/'validator-check.json').read_text())
        assert validated['sha256']==report['sha256']
        report['validator']=validated['issues']
    (OUT/'GLB.ja.md').write_text(notes(writer),encoding='utf8')
    (OUT/'glb-check.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report,indent=2))


if __name__=='__main__' and '--audit-blender' not in sys.argv:
    main()
