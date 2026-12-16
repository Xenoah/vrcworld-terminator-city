"""Read the final Unity vectors and triangle buffers to inspect contact points and interlocks.
No Unity runtime required. All coordinates here are Unity local-space metres and degrees.
"""
import json,sys,hashlib,argparse,re
from pathlib import Path
import numpy as np
from scipy.spatial import ConvexHull
from scipy.interpolate import CubicHermiteSpline
from embreex import rtcore_scene,mesh_construction
import yaml
from check_unity import array,documents,loader

def keys(base,name,times):
    clip=documents(base/'Motion'/(name+'.anim'))[7400000][1]
    out={}
    assert clip['m_AnimationClipSettings']['m_LoopTime'] and clip['m_AnimationClipSettings']['m_StopTime']==times[-1]
    for track in clip['m_PositionCurves']+clip['m_EulerCurves']:
        points=track['curve']['m_Curve']
        values=np.array([array(k['value']) for k in points])
        velocity=np.array([array(k['outSlope']) for k in points])
        assert np.array_equal(velocity,np.array([array(k['inSlope']) for k in points]))
        expr=CubicHermiteSpline([float(k['time']) for k in points],values,velocity)
        assert np.linalg.norm(expr(times[0])-expr(times[-1]))<1e-6
        out[track['path']]=(expr(times),expr(times,1))
    return out

def road_geometry(base):
    refs={yaml.load(m.read_text(),Loader=loader)['guid']:m.with_suffix('') for m in (base/'Meshes').glob('*.meta')}
    objects=documents(base/'TerminatorCity.unity')
    def tr(r):return objects[r['fileID']][1]
    def gameobject(t):return tr(t['m_GameObject'])
    def name(t):return gameobject(t)['m_Name']
    road=[];ruts=[];hubs={}
    for kind,q in objects.values():
        if kind!='MeshFilter':continue
        obj=tr(gameobject(q)['m_Component'][0]['component'])
        node=tr(obj['m_Father'])
        label=name(node)
        if label not in ['terrain','geology','rover'] and not label.startswith('Hub_'):continue
        assert np.max(abs(array(obj['m_LocalPosition'])))<=1e-6
        assert (array(obj['m_LocalRotation'],'xyzw')==[0,0,0,1]).all()
        path=refs[q['m_Mesh']['guid']]
        data=path.read_text()
        verts=bytes.fromhex(re.search('_typelessdata: ([0-9a-f]+)',data)[1])
        v=np.frombuffer(verts,dtype='<f4').reshape(-1,10)[:,:3].copy()
        raw=bytes.fromhex(re.search('m_IndexBuffer: ([0-9a-f]+)',data)[1])
        faces=np.frombuffer(raw,dtype='<u4' if 'm_IndexFormat: 1' in data else '<u2').reshape(-1,3)
        if label.startswith('Hub_'):
            assert name(tr(node['m_Father']))=='Kestrel_06'
            position=array(node['m_LocalPosition'])
            hubs.setdefault(label,(position,[]))[1].append(v[np.unique(faces)])
        else:
            chain=node
            while True:
                assert np.max(abs(array(chain['m_LocalPosition'])))<=1e-6
                assert (array(chain['m_LocalRotation'],'xyzw')==[0,0,0,1]).all()
                assert (array(chain['m_LocalScale'])==1).all()
                if chain['m_Father']['fileID']==0:break
                chain=tr(chain['m_Father'])
            (ruts if label=='rover' else road).append(v[faces])
    assert len(hubs)==6
    return hubs,np.concatenate(road),np.concatenate(ruts)

def sample(base,frequency=120):
    time=np.linspace(0,100,100*frequency+1)
    animation=keys(base,'Rover_100s',time)
    p,v=animation['Kestrel_06'];assert np.ptp(p[:,1:],axis=0).max()<1e-6
    hubs,terrain,imprints=road_geometry(base)
    mesh=rtcore_scene.EmbreeScene()
    earth=mesh_construction.TriangleMesh(mesh,terrain.astype('f'))
    grooves=rtcore_scene.EmbreeScene()
    marks=mesh_construction.TriangleMesh(grooves,imprints.astype('f'))
    wheels={}
    for name,(origin,parts) in sorted(hubs.items()):
        angles,w=animation['Kestrel_06/'+name]
        assert np.max(abs(angles[:,:2]))<1e-5
        theta=np.deg2rad(angles[:,2])
        radius=origin[1]
        slip=(p[:,0]-p[0,0])+radius*(theta-theta[0])
        travel_rate=v[:,0]+np.deg2rad(w[:,2])*radius
        # A convex hull query returns the exact lowest Y of the transformed vertices.
        wheel=np.unique(np.concatenate(parts),axis=0)
        corners=wheel[ConvexHull(wheel[:,:2]).vertices]
        sy=np.column_stack([np.sin(theta),np.cos(theta)])
        lowest=np.argmin(sy@corners[:,:2].T,axis=1)
        support=corners[lowest]
        bottom=p+origin
        bottom[:,0]+=support[:,0]*sy[:,1]-support[:,1]*sy[:,0]
        bottom[:,1]+=(support[:,:2]*sy).sum(axis=1)
        bottom[:,2]+=support[:,2]
        start=np.ascontiguousarray(bottom+[0,.1,0],dtype='f')
        downward=np.zeros_like(start);downward[:,1]=-1
        distance=mesh.run(start,downward,query='DISTANCE')
        assert np.isfinite(distance).all() and distance.max()<.2 and distance.min()>.08
        clearance=distance-.1
        track=grooves.run(start,downward,query='DISTANCE')
        relief=np.minimum(distance,track)-.1
        wheels[name]=dict(radius_m=float(radius),rotation_excursion_deg=round(float(np.ptp(angles[:,2])),4),
            slip_um=round(float(np.max(abs(slip))*1e6),4),rate_error_um_s=round(float(np.max(abs(travel_rate))*1e6),4),
            terrain_clearance_mm=[round(float(e)*1000,4) for e in [clearance.min(),clearance.max()]],
            including_raised_track_marks_mm=[round(float(e)*1000,4) for e in [relief.min(),relief.max()]])
    shoulder=animation['Kestrel_06/Elevation'][0][:,2]
    elbow=animation['Kestrel_06/Elevation/Reach'][0][:,2]
    hand=animation['Kestrel_06/Elevation/Reach/Level'][0][:,2]
    moving=abs(shoulder-shoulder[0])>1.e-4
    sensor=dict(max_speed_during_deployment_m_s=float(abs(v[moving,0]).max()),
        max_tilt_change_deg=float(np.ptp(shoulder+elbow+hand)),max_road_speed_m_s=round(float(abs(v[:,0]).max()),7))
    window=np.linspace(0,48,48*frequency+1)
    transfer=keys(base,'Freight_48s',window)
    A=transfer['Lock GateA'][0][:,1];B=transfer['Lock GateB'][0][:,1]
    press=transfer['Lock Pressure'][0][:,0];sled=transfer['Lock Sled'][0][:,2]
    assert (A.max()>.9 and B.max()>.9 and abs(A.max()-B.max())<.0001)
    openA=A>1.e-5;openB=B>1.e-5
    a=abs(press[openA]-press[0]).max();b=abs(press[openB]-press.max()).max()
    travel=np.abs(transfer['Lock Sled'][1][:,2])>1.e-4
    interlocks=dict(gate_lift_m=round(float(A.max()),4),simultaneously_open=int((openA&openB).sum()),
        gauge_error_at_open_A_deg=round(float(a),6),gauge_error_at_open_B_deg=round(float(b),6),
        stroke_m=round(float(np.ptp(sled)),4),moving_with_both_closed=int((~(openA|openB)&travel).sum()),
        pressure_angle_excursion_deg=round(float(np.ptp(press)),5))
    out=dict(scene=hashlib.sha256((base/'TerminatorCity.unity').read_bytes()).hexdigest(),samples_per_second=frequency,
        wheels=wheels,terrain_comparisons=len(time)*len(hubs),terrain_triangles=len(terrain),track_mark_triangles=len(imprints),sensor=sensor,
        gate_samples=len(window),interlocks=interlocks,description='Native mesh buffers and Hermite keyframes. Lowest vertex along the axle at each sampled time vs downward vertical terrain rays. Negative values indicate penetration in mm. Tread relief is measured separately. This is not continuous collision detection or a Unity play-mode test.')
    print(json.dumps(out,indent=2),flush=True)
    assert sensor['max_speed_during_deployment_m_s']<1e-6 and sensor['max_tilt_change_deg']<1e-3
    assert max(v['slip_um'] for v in wheels.values())<20
    assert not any(interlocks[k] for k in ('simultaneously_open','moving_with_both_closed'))
    assert max(a,b)<.001
    for tire in wheels.values():
        low,high=tire['terrain_clearance_mm']
        assert -4<low<=high<.1
        assert min(tire['including_raised_track_marks_mm'])>-12
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('assets',type=Path,nargs='?',default=Path(__file__).resolve().parents[1]/'staging/Assets/TerminatorCity')
    sample(p.parse_args().assets)
