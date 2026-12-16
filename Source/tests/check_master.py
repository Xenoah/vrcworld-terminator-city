"""Terminator City | read-only animation comparison, tested with Blender 4.3.2.

再現方法
配布用 Source に移動し、working に同じ制作版の TerminatorCity.blend と
world.json を置いて実行します。後者を生成する場合は、先に同じ .blend から
src/blender_export.py を実行し、続いて python src/build.py を実行してください。

    blender -b working/TerminatorCity.blend -t 1 --python-exit-code 1 --python tests/check_master.py

開発用配置では末尾を working/blenderqa/check_master.py に変更します。
別の場所にある JSON を照合するにはコマンド末尾に -- --world /path/world.json を付けます。
検査結果は標準出力の MASTER_QA_JSON 行です。失敗した場合は終了コード1です。
フレーム位置を検査のために変更し、終了時に復元します。保存や外部ファイル作成はしません。

Frame 1 is t=0. Compare the evaluated dependency graph (not sampled F-Curve
key data alone) against independently interpolated game-space transforms.
The fixture defines the intended mechanisms even if both input files lose the
same pivot. Update it only when intentionally editing the mechanical design.
This checks pivot pose, binding and motion, not renderer output or game runtime.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np

# Float32 Blender transform evaluation and subframe timing, plus world.json's
# rounding of local locations (1e-7 m) and key times (1e-6 s). At frame 6001 a
# float frame quantum is 0.0004883 frame, i.e. 16.3 us at 30 fps, or 0.0245 mm
# at 1.5 m/s and 0.00275 deg at 168.75 deg/s. Allow several quanta for nested
# transforms and Bezier evaluation while remaining below a fifth of a mm.
METRES = 0.00015
DEGREES = 0.01
ORTHO = 3.e-5
FPS = 30
ROVER = 'rover/Kestrel_06'
SHOULDER = ROVER+'/Elevation'
ARM = SHOULDER+'/Reach'
WRIST = ARM+'/Level'
# Full path -> source channel, period, nominal local pivot, signed min/max offset.
# Rotation offsets are degrees, translation offsets are metres.
EXPECTED = {
    'communications/Azimuth': ('ry',48,(13,1.89,-24),(-12,20)),
    'communications/Azimuth/Elevation': ('rx',48,(0,3.55,0),(-8,7)),
    ROVER: ('x',100,(-5,-2.6,-14),(-22,32)),
    SHOULDER: ('rz',100,(3.166,1.349,.276),(-63.5,0)),
    ARM: ('rz',100,(.04867244,.92872547,0),(0,77)),
    WRIST: ('rz',100,(.24949403,-1.17377712,0),(-13.5,0)),
    'station/Flow T1 -1': ('z',12,(-2.126,1.36,9.066),(-2.13,0)),
    'station/Flow T1 1': ('z',12,(2.126,1.36,6.934),(0,2.13)),
    'station/Flow E2 -1': ('z',12,(-2.126,1.36,25.066),(-2.13,0)),
    'quarters/HAB_GrowthHistory': ('x',12,(3.764,1.81,20.67),(-1.083,0)),
    'quarters/HAB_SpectralCarriage0': ('z',23,(4.766,1.443,12.573),(0,1.694)),
    'quarters/HAB_SpectralCarriage1': ('z',24,(4.766,1.443,19.427),(-1.694,0)),
    'freight/Lock Direction': ('rx',48,(2.494,.826,24),(0,180)),
    'freight/Lock Pressure': ('rx',48,(2.502,2.453,24),(-166,0)),
    'freight/Lock GateA': ('y',48,(0,0,23.13),(0,1.096)),
    'freight/Lock GateB': ('y',48,(0,0,24.87),(0,1.096)),
    'freight/Lock Sled': ('z',48,(3.542,0,24),(-1.74,1.74)),
}
HUBS = [ROVER+'/Hub_%02d'%i for i in range(1,7)]
for j,path in enumerate(HUBS):
    EXPECTED[path] = ('rz',100,((-2.26,0,2.26)[j%3],.66,1.255 if j<3 else -1.255),
                      (-math.degrees(32/.66),math.degrees(22/.66)))
REST = {'communications/Azimuth':('y',-66),
        'communications/Azimuth/Elevation':('x',-32),
        'station/Flow T1 -1':('y',90),'station/Flow T1 1':('y',-90),
        'station/Flow E2 -1':('y',90)}
# Blender (x, -z, y) -> source / game buffer (x, y, z).
TO_Y_UP = np.array([[1,0,0,0],[0,0,1,0],[0,-1,0,0],[0,0,0,1]],float)


def require(ok,message):
    if not ok:
        raise RuntimeError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def axis_matrix(axis,degrees):
    theta=np.radians(np.asarray(degrees,dtype=float))
    i='xyz'.index(axis[-1])
    j,k=(i+1)%3,(i+2)%3
    R=np.zeros(theta.shape+(3,3))
    R[...,i,i]=1.
    R[...,j,j]=R[...,k,k]=np.cos(theta)
    R[...,k,j]=np.sin(theta)
    R[...,j,k]=-np.sin(theta)
    return R


def quaternion(q):
    require(abs(np.linalg.norm(q)-1.)<1.e-5,'Invalid unit quaternion '+repr(q))
    x,y,z,w=q
    K=np.array([[0.,-z,y],[z,0.,-x],[-y,x,0.]])
    return np.eye(3)+2*(w*K+K@K)


def angle_error(A,B):
    # atan2 avoids false 0.02-degree acos errors on near-identical float matrices.
    C=A.swapaxes(-1,-2)@B
    skew=C-C.swapaxes(-1,-2)
    sin2=np.linalg.norm(skew,axis=(-2,-1))/math.sqrt(2.)
    return np.degrees(np.arctan2(sin2,np.trace(C,axis1=-2,axis2=-1)-1.))


def interpolate(a,seconds):
    x,y=np.array(a['keys'],float).T
    phase=np.remainder(seconds,x[-1])
    k=np.clip(np.searchsorted(x,phase,side='right')-1,0,len(x)-2)
    dt=x[k+1]-x[k]
    u=(phase-x[k])/dt
    if a['mode']=='linear':
        return y[k]+u*(y[k+1]-y[k])
    m=np.zeros_like(x) if a['mode']=='ease' else np.asarray(a['mode'],float)
    # Hermite basis: slopes in the game manifest are per second.
    return ((2*u**3-3*u**2+1)*y[k]+(-2*u**3+3*u**2)*y[k+1]
            +dt*((u**3-2*u**2+u)*m[k]+(u**3-u**2)*m[k+1]))


def records(items,parents=()):
    for n in items:
        path=parents+(n['name'],)
        if n.get('anim') is not None:
            yield '/'.join(path),n
        yield from records(n['kids'],path)


def path_for(o):
    names=[]
    while o and 'tc_channel' in o:
        names.append(o['tc_name'])
        o=o.parent
    require(o is not None and 'tc_module' in o,'Unbound chain '+str(names))
    return '/'.join([o['tc_module']]+names[::-1])


def geometry_count(pivot):
    # Exclude nested moving joints. A bare pivot with only animated descendants
    # would not be evidence of geometry attached to this particular channel.
    total=0
    for c in pivot.children:
        if 'tc_channel' in c:
            continue
        if c.type in ('MESH','CURVE','FONT','SURFACE') and not c.hide_render:
            total+=1
        total+=geometry_count(c)
    return total


def bindings(scene,doc):
    rows=list(records(doc['nodes']))
    anim_objects=[o for o in scene.objects if o.animation_data and o.animation_data.action]
    pivots=[o for o in scene.objects if 'tc_channel' in o]
    require(set(pivots)==set(anim_objects),'Action attachment does not match tagged pivots')
    require(len(pivots)==len(set(o.animation_data.action for o in pivots))==len(bpy.data.actions),
            'Extra, missing, or shared action')
    pairs=[(path_for(o),o) for o in pivots]
    for label,entries in [('scene',pairs),('export',rows)]:
        got=Counter(p for p,_ in entries)
        want=Counter(EXPECTED.keys())
        require(got==want,f'{label} binding mismatch: missing {want-got}, extra {got-want}')
    actual=dict(pairs)
    exported=dict(rows)
    info={}
    for path,(axis,period,origin,limits) in EXPECTED.items():
        obj=actual[path]
        node=exported[path]
        a=node['anim']
        angular=axis.startswith('r')
        require(axis==obj['tc_channel']==a['axis'],path+' channel')
        require(obj.type=='EMPTY' and obj.rotation_mode=='XYZ',path+' pivot type')
        action=obj.animation_data.action
        require(len(action.fcurves)==1,path+' action curve count')
        fc=action.fcurves[0]
        require(fc.data_path==('rotation_euler' if angular else 'location') and
                fc.array_index=='xyz'.index(axis[-1]),path+' RNA property or axis')
        require(not fc.mute and len(fc.modifiers)==1 and fc.modifiers[0].type=='CYCLES'
                and not fc.modifiers[0].mute and fc.modifiers[0].mode_after=='REPEAT',path+' cycle')
        visible=geometry_count(obj)
        require(visible>0 and sum(b['tc'] for b in node['mesh'])>0,path+' has no attached geometry')
        keys=np.array(a['keys'],float)
        require(keys[0,0]==0 and keys[-1,0]==period and (np.diff(keys[:,0])>0).all(),path+' period')
        pts=list(fc.keyframe_points)
        raw=np.array([tuple(k.co) for k in pts])
        require(keys.shape==raw.shape and np.max(abs((raw[:,0]-1)/FPS-keys[:,0]))<1.e-6,path+' key times')
        values=(raw[:,1]-raw[0,1])*(180/math.pi if angular else 1.)
        require(np.max(abs(values-keys[:,1]))<1.e-6,path+' key values')
        require(np.max(abs(np.array([values.min(),values.max()])-limits))<
                (DEGREES if angular else METRES),path+' design range')
        require(np.linalg.norm(np.array(node['p'])-origin)<METRES,path+' rest position')
        rest=axis_matrix(*REST.get(path,('x',0)))
        require(angle_error(quaternion(node['q']),rest)<DEGREES,path+' rest rotation')
        info[path]=dict(pivot=obj.name,action=action.name,axis=axis,period_s=period,
                        visible_shapes=visible,keys=len(pts))
    return actual,exported,info


def schedule(nodes):
    # 60 Hz across the entire 100-second master. Add non-grid keys, segment
    # midpoints, and hold/transition probes in the *next* cycle of every joint.
    ticks=set(np.arange(6001)/60.)
    for node in nodes.values():
        times=np.array(node['anim']['keys'])[:,0]
        for t in np.r_[times,(times[1:]+times[:-1])*.5]:
            for shift in (0.,times[-1]):
                ticks.add(float(t+shift))
        for d in (-1/120,1/120):
            ticks.add(float(times[-1]+d))
    # Float32 frame storage in Blender; do not count duplicate rounded frames.
    return np.unique(np.array([1+sec*FPS for sec in ticks],dtype=np.float32)).astype(float)


def sample_scene(scene,frames,objects):
    graph=bpy.context.evaluated_depsgraph_get()
    rows=[]
    for path,(axis,_,_,_) in EXPECTED.items():
        rows.append((objects[path],axis.startswith('r'),'xyz'.index(axis[-1])))
    matrices=np.empty((len(frames),len(rows),4,4))
    channels=np.empty((len(frames),len(rows)))
    for i,f in enumerate(frames):
        scene.frame_set(int(f),subframe=float(f-int(f)))
        for j,(obj,angular,dim) in enumerate(rows):
            evaluated=obj.evaluated_get(graph)
            matrices[i,j]=evaluated.matrix_world
            channels[i,j]=(math.degrees(evaluated.rotation_euler[dim]) if angular else
                           evaluated.location[dim])
    require(np.isfinite(matrices).all() and np.isfinite(channels).all(),'Non-finite Blender values')
    return TO_Y_UP@matrices, channels-channels[0]


def audit(scene,doc):
    require(scene.render.fps/scene.render.fps_base==FPS and scene.frame_start==1 and
            scene.frame_end==3000,'Expected a 30 fps master, frames 1 to 3000')
    require(scene.unit_settings.system=='METRIC' and scene.unit_settings.scale_length==1,'Metre scale')
    objects,nodes,info=bindings(scene,doc)
    frames=schedule(nodes)
    t=(frames-1)/FPS
    print(f'Sampling {len(frames)} evaluated poses for each of {len(info)} pivots',flush=True)
    observed,raw=sample_scene(scene,frames,objects)
    peak={}
    def measure(name,series,limit,path):
        j=int(np.argmax(series))
        err=float(series[j])
        if name not in peak or err>peak[name]['value']:
            peak[name]=dict(value=err,pivot=path,frame=float(frames[j]),seconds=float(t[j]))
        require(err<=limit,f'{path} at t={t[j]:.7f} s: {name}={err:.9g}, limit={limit:g}')
        return err

    computed={}
    index={path:j for j,path in enumerate(EXPECTED)}
    for path,j in index.items():
        n=nodes[path]
        axis=n['anim']['axis']
        angular=axis.startswith('r')
        a=interpolate(n['anim'],t)
        planned=np.tile(np.eye(4),(len(t),1,1))
        planned[:,:3,3]=n['p']
        planned[:,:3,:3]=quaternion(n['q'])
        if angular:
            planned[:,:3,:3]=quaternion(n['q'])@axis_matrix(axis,a)
        else:
            planned[:,'xyz'.index(axis),3]+=a
        parent=path.rsplit('/',1)[0]
        actual=observed[:,j]
        local=np.linalg.solve(observed[:,index[parent]],actual) if parent in index else actual
        computed[path]=computed[parent]@planned if parent in index else planned
        info[path]['channel_max_error']=measure('unwrapped_deg' if angular else 'channel_m',
                        abs(raw[:,j]-a),DEGREES if angular else METRES,path)
        for label,b,s in [('local',local,planned),('world',actual,computed[path])]:
            r=b[:,:3,:3]
            require(np.min(np.linalg.det(r))>0,path+' reflected transform')
            measure('orthonormal',np.max(abs(r.swapaxes(1,2)@r-np.eye(3)),axis=(1,2)),ORTHO,path)
            info[path][label+'_m']=measure(label+'_m',
                    np.linalg.norm(b[:,:3,3]-s[:,:3,3],axis=1),METRES,path)
            info[path][label+'_deg']=measure(label+'_deg',
                    angle_error(r,s[:,:3,:3]),DEGREES,path)

    # Physical cross-checks independent of Hermite interpolation.
    for path in HUBS:
        slip=np.abs(raw[:,index[ROVER]]+.66*np.radians(raw[:,index[path]]))
        measure('wheel_slip_m',slip,METRES,path)
    tilt=np.abs(sum(raw[:,index[path]] for path in (SHOULDER,ARM,WRIST)))
    measure('wrist_level_deg',tilt,DEGREES,WRIST)
    return dict(blender=bpy.app.version_string,actions=len(info),frames_per_pivot=len(frames),
                sampled_transforms=len(frames)*len(info),fps=FPS,uniform_hz=60,uniform_seconds=100,
                last_probe_s=float(t[-1]),tolerance=dict(m=METRES,deg=DEGREES,orthonormal=ORTHO),
                worst=peak,pivots=info)


def main():
    parser=argparse.ArgumentParser()
    blend=Path(bpy.data.filepath).resolve()
    parser.add_argument('--world',type=Path,default=blend.with_name('world.json'))
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    scene=bpy.context.scene
    saved=(scene.frame_current,scene.frame_subframe)
    stamps={p.name:digest(p) for p in (blend,args.world)}
    try:
        report=audit(scene,json.loads(args.world.read_text(encoding='utf8')))
    finally:
        scene.frame_set(saved[0],subframe=saved[1])
    require(stamps=={p.name:digest(p) for p in (blend,args.world)},'Inputs changed while sampling')
    report['sha256']=stamps
    print('MASTER_QA_JSON '+json.dumps(report,allow_nan=False,sort_keys=True,separators=(',',':')))
    print('MASTER_QA_OK',report['sampled_transforms'],'evaluated transforms')


if __name__=='__main__':
    main()
